"""Each `verify` check must reject its failing fixture and accept the clean one.

Run: uv run python -m unittest discover -s tests
"""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures"
sys.path.insert(0, str(ROOT / "scripts"))

import verify  # noqa: E402  # pyright: ignore[reportMissingImports]


def files(name):
    return sorted((FIXTURES / name).glob("*.md"))


class VerifyChecks(unittest.TestCase):
    def test_lint_rejects_skipped_heading_level(self):
        self.assertTrue(verify.check_lint(ROOT, files("lint-fail")))

    def test_links_reject_missing_target(self):
        failures = verify.check_links(FIXTURES / "broken-link", files("broken-link"))
        self.assertEqual(failures, ["README.md: broken link does-not-exist.md"])

    def test_doc_refs_reject_missing_document(self):
        failures = verify.check_doc_refs(FIXTURES / "dangling-ref", files("dangling-ref"))
        self.assertEqual(failures, ["README.md: dangling reference `docs/99-missing`"])

    def test_lock_rejects_malformed_entries(self):
        failures = verify.check_lock(FIXTURES / "lock-malformed", [])
        expected = [
            "short-sha: pin is not a valid git-sha",
            "hosted-with-pin: ships_hooks missing or not bool",
            "hosted-with-pin: unknown status 'enabled-everywhere'",
            "hosted-with-pin: a hosted service has no pin and an https endpoint",
        ]
        self.assertEqual(failures, expected)

    def test_lock_missing_file_fails(self):
        self.assertEqual(verify.check_lock(FIXTURES / "broken-link", []), ["third-party.lock.toml is missing"])

    def test_grade_rejects_unknown_value(self):
        failures = verify.check_grade(FIXTURES / "grade-invalid", [])
        self.assertEqual(len(failures), 1)
        self.assertIn("enforced-ish", failures[0])

    def test_grade_missing_manifest_fails(self):
        self.assertEqual(
            verify.check_grade(FIXTURES / "broken-link", []),
            ["aek.yaml is missing, so the adoption grade is undeclared"],
        )

    def test_repository_declares_advisory(self):
        self.assertEqual(verify.GRADE.findall((ROOT / "aek.yaml").read_text()), ["advisory"])

    def test_repository_lock_is_valid(self):
        self.assertEqual(verify.check_lock(ROOT, []), [])

    def test_clean_fixture_passes_every_check(self):
        root = FIXTURES / "clean"
        for name, check in verify.CHECKS:
            with self.subTest(check=name):
                self.assertEqual(check(ROOT if name == "markdown lint" else root, files("clean")), [])

    def test_fixtures_are_excluded_from_the_repository_scan(self):
        self.assertFalse(any("fixtures" in p.parts for p in verify.markdown_files(ROOT)))


if __name__ == "__main__":
    unittest.main()
