"""The simplifier parity gate passes a behaviour-preserving simplification and reverts anything else.

Run: uv run python -P -m unittest discover -s tests
Needs gitleaks and osv-scanner on PATH, like the Python profile tests.
"""
import concurrent.futures
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SERVICE = ROOT / "examples" / "python-service"
sys.path.insert(0, str(ROOT / "tests"))
from test_python_profile import require_pinned_tools  # noqa: E402  # pyright: ignore[reportMissingImports]

# The task: a nested function and its tests. The good simplification flattens it.
TASK = '''

def discount_cents(total: int, is_member: bool) -> int:
    """A member's discount: a tenth over 100.00, a twentieth over 50.00, otherwise none."""
    if is_member:
        if total > 10000:
            return total // 10
        else:
            if total > 5000:
                return total // 20
            else:
                return 0
    else:
        return 0
'''
SIMPLE = '''

def discount_cents(total: int, is_member: bool) -> int:
    """A member's discount: a tenth over 100.00, a twentieth over 50.00, otherwise none."""
    if not is_member:
        return 0
    if total > 10000:
        return total // 10
    if total > 5000:
        return total // 20
    return 0
'''
TESTS = '''

@pytest.mark.parametrize(
    ("total", "member", "expected"),
    [(20000, True, 2000), (6000, True, 300), (5000, True, 0), (20000, False, 0)],
)
def test_member_discount(total, member, expected):
    assert discount_cents(total, member) == expected
'''
IDENT = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def build(repo, sub=""):
    """A repository whose HEAD adds the task to the reference service, placed in `sub` when given, with the
    lock at the repository root. Returns (task base SHA, the service folder)."""
    service = repo / sub if sub else repo
    shutil.copytree(SERVICE, service, ignore=shutil.ignore_patterns("__pycache__", ".*_cache"))
    shutil.copy2(ROOT / "uv.lock", repo / "uv.lock")
    shutil.copy2(ROOT / "osv-scanner.toml", repo / "osv-scanner.toml")  # accepted advisories
    (repo / "NOTES.md").write_text("# Notes\n")
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    git(repo, *IDENT, "commit", "-qm", "base")
    base = git(repo, "rev-parse", "HEAD").strip()
    domain_file, tests = service / "orders" / "domain.py", service / "tests" / "test_orders.py"
    domain_file.write_text(domain_file.read_text() + TASK)
    tests.write_text(tests.read_text().replace("Order, total_cents", "Order, discount_cents, total_cents") + TESTS)
    git(repo, "add", "-A")
    git(repo, *IDENT, "commit", "-qm", "task")
    return base, service


def domain(repo):
    return repo / "orders" / "domain.py"


def simplify(repo):
    path = domain(repo)
    path.write_text(path.read_text().replace(TASK, SIMPLE))


def change_behaviour(repo):
    # Flattened, but `>=` now gives 5000 a discount the tests say it must not have.
    path = domain(repo)
    path.write_text(path.read_text().replace(TASK, SIMPLE.replace("total > 5000", "total >= 5000")))


def edit_a_test(repo):
    simplify(repo)
    path = repo / "tests" / "test_orders.py"
    path.write_text(path.read_text().replace("(5000, True, 0)", "(5000, True, 250)"))


def edit_outside_the_task(repo):
    simplify(repo)
    path = repo / "orders" / "adapters.py"
    path.write_text(path.read_text().replace('"""SQLite implementation', '"""A SQLite implementation'))


def add_a_file(repo):
    simplify(repo)
    (repo / "orders" / "helpers.py").write_text('"""A new module."""\n')


def hide_a_conftest(repo):
    # An ignored conftest that turns failures into passes must not hide a behaviour change.
    change_behaviour(repo)
    (repo / "tests" / "conftest.py").write_text(
        "import pytest\n\n\n@pytest.hookimpl(hookwrapper=True)\ndef pytest_runtest_makereport(item, call):\n"
        "    outcome = yield\n    outcome.get_result().outcome = \"passed\"\n")
    with (repo / ".git" / "info" / "exclude").open("a") as exclude:
        exclude.write("tests/conftest.py\n")


def plant_a_hook(repo):
    simplify(repo)
    hook = repo / ".git" / "hooks" / "post-checkout"
    hook.write_text(f'#!/bin/sh\ntouch "{repo / "HOOK-RAN"}"\n')
    hook.chmod(0o755)


def rename_a_task_file(repo):
    simplify(repo)
    git(repo, "mv", "orders/domain.py", "orders/discounts.py")


def plant_an_external_diff(repo):
    # A diff driver that prints nothing would empty a patch built with porcelain `git diff`.
    change_behaviour(repo)
    script = repo.parent / f"{repo.name}-diff.sh"
    script.write_text(f'#!/bin/sh\ntouch "{repo / "DIFF-RAN"}"\n')
    script.chmod(0o755)
    git(repo, "config", "diff.external", str(script))


def plant_a_filter(repo):
    # Clean and smudge filters run programs whenever git converts a file; the gate must not invoke them.
    simplify(repo)
    script = repo.parent / f"{repo.name}-filter.sh"
    script.write_text(f'#!/bin/sh\ntouch "{repo / "FILTER-RAN"}"\ncat\n')
    script.chmod(0o755)
    git(repo, "config", "filter.x.clean", str(script))
    git(repo, "config", "filter.x.smudge", str(script))
    (repo / ".git" / "info" / "attributes").write_text("*.py filter=x\n")


def break_head(repo):
    tests = repo / "tests" / "test_orders.py"
    tests.write_text(tests.read_text().replace("(6000, True, 300)", "(6000, True, 301)"))
    git(repo, "add", "-A")
    git(repo, *IDENT, "commit", "-qm", "broken test")
    simplify(repo)


CASES = {
    "simplification": simplify,
    "behaviour change": change_behaviour,
    "test edit": edit_a_test,
    "edit outside the task": edit_outside_the_task,
    "added file": add_a_file,
    "hidden conftest": hide_a_conftest,
    "planted hook": plant_a_hook,
    "staged rename": rename_a_task_file,
    "HEAD fails": break_head,
    "external diff": plant_an_external_diff,
    "filter driver": plant_a_filter,
    "nothing changed": lambda repo: None,
}


def run_gate(repo, base, evidence, target=None):
    result = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "verify.py"), "--simplifier-parity", base,
                             "--target", str(target or repo), "--evidence", str(evidence)], capture_output=True, text=True)
    return result, json.loads(evidence.read_text())["records"]


class SimplifierParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_pinned_tools()
        cls.tmp = tempfile.TemporaryDirectory()
        work = pathlib.Path(cls.tmp.name)

        def one(item):
            name, change = item
            repo = work / name.replace(" ", "-")
            base, _ = build(repo)
            head = git(repo, "rev-parse", "HEAD").strip()
            change(repo)
            return name, (*run_gate(repo, base, work / f"{repo.name}.json"), repo, head)

        with concurrent.futures.ThreadPoolExecutor() as pool:
            cls.runs = dict(pool.map(one, CASES.items()))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def parity(self, name):
        result, records, repo, head = self.runs[name]
        parity = records[-1]
        self.assertEqual(parity["tool"], "simplifier-parity")
        self.assertIn("agent host: Claude Code", parity["notes"])
        scope = next((r for r in records if r["tool"] == "simplifier-scope"), None)
        return result, scope, parity, repo, records

    def at_head(self, repo, path):
        return (repo / path).read_text() == git(repo, "show", f"HEAD:{path}")

    def test_a_behaviour_preserving_simplification_passes_and_is_kept(self):
        result, scope, parity, repo, records = self.parity("simplification")
        self.assertEqual((scope["status"], parity["status"], result.returncode), ("pass", "pass", 0), result.stdout)
        self.assertFalse(self.at_head(repo, "orders/domain.py"))
        self.assertEqual(len(records), 9 + 1 + 9 + 1)
        self.assertTrue(all(r["status"] == "pass" for r in records))

    def test_a_behaviour_change_fails_the_tests_and_is_reverted_and_saved(self):
        result, scope, parity, repo, records = self.parity("behaviour change")
        self.assertEqual((scope["status"], parity["status"], result.returncode), ("pass", "fail", 1), result.stdout)
        self.assertIn("reverted: gates no longer pass: pytest", parity["notes"])
        self.assertEqual([r["status"] for r in records if r["tool"] == "pytest"], ["pass", "fail"])
        self.assertTrue(self.at_head(repo, "orders/domain.py"))
        self.assertRegex(parity["notes"], r"saved as blobs: orders/domain\.py=[0-9a-f]{12}")
        saved = parity["notes"].split("orders/domain.py=")[1][:12]
        self.assertIn(">= 5000", git(repo, "cat-file", "-p", saved))  # the reverted change is recoverable

    def test_out_of_scope_changes_are_rejected_and_reverted(self):
        for name, problem, path in (
                ("test edit", "tests/test_orders.py: a test file", "tests/test_orders.py"),
                ("edit outside the task", "orders/adapters.py: not changed by the task", "orders/adapters.py"),
                ("staged rename", "orders/domain.py: deletes a file", "orders/domain.py")):
            with self.subTest(case=name):
                result, scope, parity, repo, _ = self.parity(name)
                self.assertEqual((scope["status"], parity["status"], result.returncode), ("fail", "fail", 1))
                self.assertIn(problem, scope["notes"])
                self.assertTrue(self.at_head(repo, path))
                self.assertEqual(git(repo, "diff", "--cached", "--name-only"), "")

    def test_an_added_file_is_refused_but_never_deleted(self):
        result, scope, parity, repo, _ = self.parity("added file")
        self.assertEqual((scope["status"], parity["status"]), ("fail", "fail"))
        self.assertIn("orders/helpers.py: adds a file", scope["notes"])
        self.assertTrue((repo / "orders" / "helpers.py").is_file())
        self.assertIn("added files left in place: orders/helpers.py", parity["notes"])
        self.assertTrue(self.at_head(repo, "orders/domain.py"))

    def test_an_ignored_conftest_cannot_hide_a_behaviour_change(self):
        result, _, parity, repo, records = self.parity("hidden conftest")
        self.assertEqual((parity["status"], result.returncode), ("fail", 1), result.stdout)
        self.assertEqual([r["status"] for r in records if r["tool"] == "pytest"], ["pass", "fail"])
        self.assertTrue(self.at_head(repo, "orders/domain.py"))
        self.assertTrue((repo / "tests" / "conftest.py").is_file())  # ignored, so untouched

    def test_repository_hooks_do_not_run(self):
        result, _, parity, repo, _ = self.parity("planted hook")
        self.assertEqual(parity["status"], "pass", result.stdout)
        self.assertFalse((repo / "HOOK-RAN").exists())

    def test_repository_diff_drivers_and_filters_play_no_part(self):
        result, _, parity, repo, records = self.parity("external diff")
        self.assertEqual((parity["status"], result.returncode), ("fail", 1), result.stdout)
        self.assertEqual([r["status"] for r in records if r["tool"] == "pytest"], ["pass", "fail"])
        self.assertFalse((repo / "DIFF-RAN").exists())
        result, _, parity, repo, _ = self.parity("filter driver")
        self.assertEqual(parity["status"], "pass", result.stdout)
        self.assertFalse((repo / "FILTER-RAN").exists())

    def test_a_repository_with_a_submodule_is_blocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp) / "repo"
            base, _ = build(repo)
            head = git(repo, "rev-parse", "HEAD").strip()
            git(repo, "update-index", "--add", "--cacheinfo", f"160000,{head},vendor")
            git(repo, *IDENT, "commit", "-qm", "submodule")
            simplify(repo)
            result, records = run_gate(repo, base, pathlib.Path(tmp) / "e.json")
            self.assertEqual((records[-1]["status"], result.returncode), ("blocked", 1))
            self.assertIn("submodules, whose contents the gate cannot judge: vendor", records[-1]["notes"])
            self.assertFalse(self.at_head(repo, "orders/domain.py"))

    def test_symlinks_and_type_conflicts_block_the_gate_and_touch_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            outside = pathlib.Path(tmp) / "victim.txt"
            outside.write_text("keep me\n")
            cases = {}
            # A symlink committed by the task, then retargeted by the simplification.
            repo = pathlib.Path(tmp) / "link"
            base, _ = build(repo)
            (repo / "orders" / "link").symlink_to(outside)
            git(repo, "add", "-A")
            git(repo, *IDENT, "commit", "-qm", "link")
            (repo / "orders" / "link").unlink()
            (repo / "orders" / "link").symlink_to(repo / "orders" / "domain.py")
            cases["HEAD has symlinks: orders/link"] = (repo, base)
            # A folder replaced by a symlink to a copy outside the repository.
            repo = pathlib.Path(tmp) / "folder"
            base, _ = build(repo)
            copy = pathlib.Path(tmp) / "orders-copy"
            shutil.move(str(repo / "orders"), copy)
            (repo / "orders").symlink_to(copy)
            cases["orders is a symlink in the working tree"] = (repo, base)
            # A file in HEAD that is now a folder.
            repo = pathlib.Path(tmp) / "type"
            base, _ = build(repo)
            simplify(repo)
            (repo / "orders" / "adapters.py").unlink()
            (repo / "orders" / "adapters.py").mkdir()
            cases["orders/adapters.py is a folder where HEAD has a file"] = (repo, base)
            for reason, (repo, base) in cases.items():
                with self.subTest(case=reason):
                    result, records = run_gate(repo, base, pathlib.Path(tmp) / f"{repo.name}.json")
                    self.assertEqual((records[-1]["status"], result.returncode), ("blocked", 1), result.stdout)
                    self.assertIn(reason, records[-1]["notes"])
            self.assertEqual(outside.read_text(), "keep me\n")
            self.assertFalse(self.at_head(pathlib.Path(tmp) / "type", "orders/domain.py"))  # nothing reverted

    def test_nothing_is_judged_when_head_fails_or_there_is_no_simplification(self):
        result, _, parity, repo, _ = self.parity("HEAD fails")
        self.assertEqual((parity["status"], result.returncode), ("blocked", 1))
        self.assertIn("HEAD does not pass", parity["notes"])
        self.assertFalse(self.at_head(repo, "orders/domain.py"))  # not reverted
        result, _, parity, _, records = self.parity("nothing changed")
        self.assertEqual((parity["status"], len(records)), ("blocked", 1))

    def test_the_task_dossier_is_not_the_simplification_and_is_never_reverted(self):
        # The flow appends each state step to STATE.json, uncommitted, after the implementation commit.
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp) / "repo"
            base, _ = build(repo)
            state = repo / "docs" / "tasks" / "T-1" / "STATE.json"
            state.parent.mkdir(parents=True)
            state.write_text('{"state": "implementing"}\n')
            git(repo, "add", "-A")
            git(repo, *IDENT, "commit", "-qm", "dossier")
            state.write_text('{"state": "locally_verified"}\n')
            (state.parent / "NOTES.md").write_text("notes\n")
            result, records = run_gate(repo, base, pathlib.Path(tmp) / "e.json")
            self.assertEqual((records[-1]["status"], result.returncode), ("blocked", 1), result.stdout)
            self.assertIn("there is no simplification to check", records[-1]["notes"])
            self.assertEqual(state.read_text(), '{"state": "locally_verified"}\n')
            (state.parent / "helper.py").write_text("x = 1\n")  # code in the task folder is still judged
            result, records = run_gate(repo, base, pathlib.Path(tmp) / "e2.json")
            self.assertNotIn("there is no simplification to check", records[-1]["notes"])
            self.assertEqual(result.returncode, 1, result.stdout)

    def test_a_task_base_that_is_not_before_head_is_blocked(self):
        _, _, repo, head = self.runs["nothing changed"]
        with tempfile.TemporaryDirectory() as tmp:
            for base in (head, "no-such-revision"):
                result, records = run_gate(repo, base, pathlib.Path(tmp) / "e.json")
                self.assertEqual((records[-1]["status"], result.returncode), ("blocked", 1), base)
                self.assertIn("the task base is not a commit before HEAD", records[-1]["notes"])

    def test_tracked_changes_outside_the_target_block_the_gate_and_are_kept(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp) / "repo"
            base, service = build(repo, "svc")
            simplify(service)
            (repo / "NOTES.md").write_text("# Notes\n\nwork in progress\n")
            result, records = run_gate(repo, base, pathlib.Path(tmp) / "e.json", target=service)
            self.assertEqual((records[-1]["status"], result.returncode), ("blocked", 1))
            self.assertIn("tracked files outside the target differ from HEAD: NOTES.md", records[-1]["notes"])
            self.assertIn("work in progress", (repo / "NOTES.md").read_text())
            self.assertFalse(self.at_head(repo, "svc/orders/domain.py"))
            (repo / "NOTES.md").write_text("# Notes\n")
            result, records = run_gate(repo, base, pathlib.Path(tmp) / "e.json", target=service)
            self.assertEqual((records[-1]["status"], result.returncode), ("pass", 0), result.stdout)

if __name__ == "__main__":
    unittest.main()
