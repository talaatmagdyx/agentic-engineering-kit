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

    def test_clean_fixture_passes_every_check(self):
        root = FIXTURES / "clean"
        for name, check in verify.CHECKS:
            with self.subTest(check=name):
                self.assertEqual(check(ROOT if name == "markdown lint" else root, files("clean")), [])

    def test_fixtures_are_excluded_from_the_repository_scan(self):
        self.assertFalse(any("fixtures" in p.parts for p in verify.markdown_files(ROOT)))


if __name__ == "__main__":
    unittest.main()
