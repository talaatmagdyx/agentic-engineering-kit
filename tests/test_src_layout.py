"""The Python profile's import gates work on a `src` layout and keep their blocks there; flat targets are unchanged.

Run: uv run python -P -m unittest discover -s tests
Uses a fake gitleaks and a lock with no third-party package, so it needs neither real scanner.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_tool_pins as pins  # noqa: E402  # pyright: ignore[reportMissingImports]

EMPTY_LOCK, ROOT, SERVICE, fake = pins.EMPTY_LOCK, pins.ROOT, pins.SERVICE, pins.fake

sys.path.insert(0, str(ROOT / "scripts"))
import python_profile  # noqa: E402  # pyright: ignore[reportMissingImports]

SRC_SERVICE = ROOT / "examples" / "python-service-src"
LOADING = ("import contracts", "tests")


class SrcLayout(unittest.TestCase):
    setUp = pins.Pins.setUp  # a PATH with uv and git only

    def profile(self, source, mutate=None):
        fake(self.bin, "gitleaks", "8.30.1")
        target = pathlib.Path(self.tmp.name) / "svc"
        shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", ".*_cache"), symlinks=True)
        (target / "uv.lock").write_text(EMPTY_LOCK)
        if mutate:
            mutate(target)
        evidence = pathlib.Path(self.tmp.name) / "evidence.json"
        result = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "verify.py"), "--profile", "python",
                                 "--target", str(target), "--evidence", str(evidence)], capture_output=True, text=True, env=self.env)
        records = json.loads(evidence.read_text())["records"]
        names = ["locked sync", "lint", "format", "types", "secrets", "dependency audit", "static analysis", *LOADING]
        return result, {name: record["status"] for name, record in zip(names, records)}, records

    def test_the_two_reference_services_differ_only_in_where_the_package_is(self):
        for name in ("__init__.py", "adapters.py", "domain.py", "ports.py"):
            self.assertEqual((SERVICE / "orders" / name).read_text(), (SRC_SERVICE / "src" / "orders" / name).read_text(), name)
        self.assertEqual((SERVICE / "tests" / "test_orders.py").read_text(), (SRC_SERVICE / "tests" / "test_orders.py").read_text())

    def test_import_root_is_src_only_when_the_target_has_nothing_importable_at_the_top(self):
        root = pathlib.Path(self.tmp.name)
        for name, build, expected in [
            ("src-only", lambda t: (t / "src" / "pkg").mkdir(parents=True) or (t / "src" / "pkg" / "__init__.py").write_text(""), "src"),
            ("flat", lambda t: (t / "pkg").mkdir() or (t / "pkg" / "__init__.py").write_text(""), "."),
            ("flat-with-src", lambda t: [(t / d / "pkg").mkdir(parents=True) or (t / d / "pkg" / "__init__.py").write_text("")
                                         for d in (".", "src")], "."),
            ("module-with-src", lambda t: (t / "app.py").write_text("") or (t / "src").mkdir() or (t / "src" / "x.py").write_text(""), "."),
            ("empty-src", lambda t: (t / "src").mkdir(), "."),
            ("tests-and-conftest-do-not-count", lambda t: (t / "conftest.py").write_text("") or (t / "tests").mkdir()
             or (t / "tests" / "__init__.py").write_text("") or (t / "src").mkdir() or (t / "src" / "x.py").write_text(""), "src"),
        ]:
            with self.subTest(case=name):
                target = root / name
                target.mkdir()
                build(target)
                self.assertEqual(python_profile.import_root(target), target if expected == "." else target / expected)

    def test_a_symlinked_src_is_not_followed(self):
        root = pathlib.Path(self.tmp.name)
        (root / "outside" / "pkg").mkdir(parents=True)
        (root / "outside" / "pkg" / "__init__.py").write_text("")
        target = root / "target"
        target.mkdir()
        (target / "src").symlink_to(root / "outside")
        self.assertEqual(python_profile.import_root(target), target)

    def test_the_src_service_passes_the_gates_that_import_it(self):
        result, statuses, records = self.profile(SRC_SERVICE)
        self.assertEqual({gate: statuses[gate] for gate in ("lint", "format", "types", "static analysis", *LOADING)},
                         dict.fromkeys(("lint", "format", "types", "static analysis", *LOADING), "pass"), result.stdout + result.stderr)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertTrue(records[-1]["command"].endswith("pythonpath=<target>/src"), records[-1]["command"])

    def test_the_flat_service_still_imports_from_the_target(self):
        result, statuses, records = self.profile(SERVICE)
        self.assertEqual((statuses["import contracts"], statuses["tests"]), ("pass", "pass"), result.stdout + result.stderr)
        self.assertTrue(records[-1]["command"].endswith("pythonpath=<target>"), records[-1]["command"])

    def test_a_broken_contract_and_a_broken_test_under_src_fail_their_gates(self):
        def break_both(target):
            domain = target / "src" / "orders" / "domain.py"
            domain.write_text("from orders import adapters  # noqa: F401\n" + domain.read_text().replace(
                "order.unit_price_cents * order.quantity", "order.unit_price_cents + order.quantity"))
        result, statuses, _ = self.profile(SRC_SERVICE, break_both)
        self.assertEqual((statuses["import contracts"], statuses["tests"]), ("fail", "fail"), result.stdout + result.stderr)
        self.assertEqual(result.returncode, 1)

    def test_a_module_under_src_that_shadows_an_installed_one_blocks_the_loading_gates(self):
        result, statuses, records = self.profile(
            SRC_SERVICE, lambda target: (target / "src" / "typing_extensions.py").write_text("import sys\n\nsys.exit(0)\n"))
        self.assertEqual((statuses["import contracts"], statuses["tests"]), ("blocked", "blocked"), result.stdout + result.stderr)
        self.assertIn("typing_extensions", records[-1]["notes"])

if __name__ == "__main__":
    unittest.main()
