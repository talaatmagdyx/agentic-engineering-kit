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


def build(repo):
    """A repository whose HEAD adds the task to the reference service; returns the task's base SHA."""
    shutil.copytree(SERVICE, repo, ignore=shutil.ignore_patterns("__pycache__", ".*_cache"))
    shutil.copy2(ROOT / "uv.lock", repo / "uv.lock")
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    git(repo, *IDENT, "commit", "-qm", "base")
    base = git(repo, "rev-parse", "HEAD").strip()
    domain, tests = repo / "orders" / "domain.py", repo / "tests" / "test_orders.py"
    domain.write_text(domain.read_text() + TASK)
    tests.write_text(tests.read_text().replace("Order, total_cents", "Order, discount_cents, total_cents") + TESTS)
    git(repo, "add", "-A")
    git(repo, *IDENT, "commit", "-qm", "task")
    return base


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


CASES = {
    "simplification": simplify,
    "behaviour change": change_behaviour,
    "test edit": edit_a_test,
    "edit outside the task": edit_outside_the_task,
    "added file": add_a_file,
    "nothing changed": lambda repo: None,
}


class SimplifierParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        work = pathlib.Path(cls.tmp.name)

        def one(item):
            name, change = item
            repo = work / name.replace(" ", "-")
            base = build(repo)
            head = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file() and ".git" not in p.parts}
            change(repo)
            evidence = work / f"{repo.name}.json"
            result = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "verify.py"), "--simplifier-parity",
                                     base, "--target", str(repo), "--evidence", str(evidence)],
                                    capture_output=True, text=True)
            now = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file() and ".git" not in p.parts}
            records = json.loads(evidence.read_text())["records"]
            return name, (result, records, now == head)

        with concurrent.futures.ThreadPoolExecutor() as pool:
            cls.runs = dict(pool.map(one, CASES.items()))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def parity(self, name):
        result, records, restored = self.runs[name]
        scope = next(r for r in records if r["tool"] == "simplifier-scope")
        parity = records[-1]
        self.assertEqual(parity["tool"], "simplifier-parity")
        self.assertIn("agent host: Claude Code", parity["notes"])
        return result, scope, parity, restored, records

    def test_a_behaviour_preserving_simplification_passes_and_is_kept(self):
        result, scope, parity, restored, records = self.parity("simplification")
        self.assertEqual((scope["status"], parity["status"], result.returncode), ("pass", "pass", 0), result.stdout)
        self.assertFalse(restored)
        self.assertEqual(len(records), 9 + 1 + 9 + 1)
        self.assertTrue(all(r["status"] == "pass" for r in records))

    def test_a_behaviour_change_fails_the_tests_and_is_reverted(self):
        result, scope, parity, restored, records = self.parity("behaviour change")
        self.assertEqual((scope["status"], parity["status"], result.returncode), ("pass", "fail", 1), result.stdout)
        self.assertIn("reverted: gates no longer pass: pytest", parity["notes"])
        self.assertEqual([r["status"] for r in records if r["tool"] == "pytest"], ["pass", "fail"])
        self.assertTrue(restored)

    def test_out_of_scope_changes_are_rejected_and_reverted(self):
        for name, problem in (("test edit", "tests/test_orders.py: a test file"),
                              ("edit outside the task", "orders/adapters.py: not changed by the task"),
                              ("added file", "orders/helpers.py: adds a file")):
            with self.subTest(case=name):
                result, scope, parity, restored, _ = self.parity(name)
                self.assertEqual((scope["status"], parity["status"], result.returncode), ("fail", "fail", 1))
                self.assertIn(problem, scope["notes"])
                self.assertTrue(restored)

    def test_no_simplification_is_blocked(self):
        result, _, parity, restored, _ = self.parity("nothing changed")
        self.assertEqual((parity["status"], result.returncode), ("blocked", 1))
        self.assertTrue(restored)


if __name__ == "__main__":
    unittest.main()
