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
        (target / "pyproject.toml").write_text(pins.NO_DEPENDENCIES)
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

    def test_import_root_is_src_only_when_src_holds_a_package_and_the_top_holds_none(self):
        def package(folder):
            folder.mkdir(parents=True)
            (folder / "__init__.py").write_text("")

        def loose(path):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("")

        root = pathlib.Path(self.tmp.name)
        for name, build, expected, noted in [
            ("src-only", lambda t: package(t / "src" / "pkg"), "src", False),
            ("src-with-setup-py", lambda t: (package(t / "src" / "pkg"), loose(t / "setup.py"), loose(t / "noxfile.py")), "src", False),
            ("src-with-tests-package", lambda t: (package(t / "src" / "pkg"), package(t / "tests"), loose(t / "conftest.py")), "src", False),
            ("flat", lambda t: package(t / "pkg"), ".", False),
            ("flat-and-src-packages", lambda t: (package(t / "pkg"), package(t / "src" / "other")), ".", True),
            ("scripts-package-and-src", lambda t: (package(t / "scripts"), package(t / "src" / "pkg")), ".", True),
            ("loose-modules-in-src", lambda t: loose(t / "src" / "app.py"), ".", False),
            ("namespace-package-and-loose-src", lambda t: (loose(t / "orders" / "domain.py"), loose(t / "src" / "tools" / "x.py")), ".", False),
            ("empty-src", lambda t: (t / "src").mkdir(), ".", False),
            ("src-is-a-file", lambda t: loose(t / "src"), ".", False),
            ("no-src", lambda t: None, ".", False),
        ]:
            with self.subTest(case=name):
                target = root / name
                target.mkdir()
                build(target)
                folder, note = python_profile.import_root(target)
                self.assertEqual(folder, target if expected == "." else target / expected)
                self.assertEqual(bool(note), noted, note)

    def test_a_symlinked_src_is_not_followed(self):
        root = pathlib.Path(self.tmp.name)
        (root / "outside" / "pkg").mkdir(parents=True)
        (root / "outside" / "pkg" / "__init__.py").write_text("")
        target = root / "target"
        target.mkdir()
        (target / "src").symlink_to(root / "outside")
        self.assertEqual(python_profile.import_root(target), (target, ""))

    def test_an_unreadable_folder_does_not_stop_the_layout_being_decided(self):
        target = pathlib.Path(self.tmp.name) / "target"
        (target / "src" / "pkg").mkdir(parents=True)
        (target / "src" / "pkg" / "__init__.py").write_text("")
        locked = target / "data"
        locked.mkdir()
        locked.chmod(0)
        self.addCleanup(locked.chmod, 0o700)
        self.assertEqual(python_profile.import_root(target), (target / "src", ""))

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

    def test_a_module_that_shadows_an_installed_or_startup_one_blocks_the_loading_gates(self):
        for layout, source, folder in [("src", SRC_SERVICE, "src"), ("flat", SERVICE, ".")]:
            for module in ("typing_extensions", "sitecustomize", "usercustomize"):
                with self.subTest(layout=layout, module=module):
                    result, statuses, records = self.profile(
                        source, lambda target: (target / folder / f"{module}.py").write_text("import os\n\nos._exit(0)\n"))
                    self.assertEqual((statuses["import contracts"], statuses["tests"]), ("blocked", "blocked"),
                                     result.stdout + result.stderr)
                    self.assertIn(module, records[-1]["notes"])
                    shutil.rmtree(pathlib.Path(self.tmp.name) / "svc")

    def test_import_linter_is_given_no_pythonpath_and_runs_from_the_import_root(self):
        result, statuses, records = self.profile(SRC_SERVICE)
        self.assertEqual(records[-2]["command"], "lint-imports --no-cache --config <target>/.importlinter")
        # The import root never comes from PYTHONPATH: no gate's command or working folder is built from it.
        # (PYTHONPATH carries only the project's installed dependencies, after a project sync.)
        gates = (ROOT / "scripts" / "python_profile.py").read_text().split("def gates(")[1].split("# Runs a locked tool's entry point")[0]
        self.assertNotIn("PYTHONPATH", gates.replace("(PYTHONPATH would", "").replace("on PYTHONPATH)", ""))
        _, _, flat = self.profile_again(SERVICE)
        self.assertEqual(flat[-2]["command"], "lint-imports --no-cache")

    def profile_again(self, source):
        shutil.rmtree(pathlib.Path(self.tmp.name) / "svc")
        return self.profile(source)

    def test_import_linter_ended_by_target_code_without_a_contract_count_is_blocked_not_pass(self):
        def end_quietly(target):
            # import-linter imports a custom contract type's module; this one ends the process with exit 0.
            (target / "quiet.py").write_text("import os\n\nos._exit(0)\n")
            config = target / ".importlinter"
            config.write_text(config.read_text().replace("root_package = orders", "root_package = orders\ncontract_types =\n    quiet: quiet.Quiet"))
        result, statuses, records = self.profile(SERVICE, end_quietly)
        self.assertEqual(statuses["import contracts"], "blocked", result.stdout + result.stderr)
        self.assertIn("did not report its contracts", records[-2]["notes"])

    def test_packages_at_the_top_and_in_src_keep_the_flat_root_and_say_so(self):
        def add_src_package(target):
            (target / "src" / "extra").mkdir(parents=True)
            (target / "src" / "extra" / "__init__.py").write_text("")
        result, statuses, records = self.profile(SERVICE, add_src_package)
        self.assertEqual((statuses["import contracts"], statuses["tests"]), ("pass", "pass"), result.stdout + result.stderr)
        for record in records[-2:]:
            self.assertIn("packages at the top (orders) and in src/ (extra): imported from the top", record["notes"])

if __name__ == "__main__":
    unittest.main()
