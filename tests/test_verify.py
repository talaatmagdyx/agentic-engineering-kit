"""Each `verify` check must reject its failing fixture and accept the clean one.

Run: uv run python -P -m unittest discover -s tests
"""
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures"
sys.path.append(str(ROOT / "scripts"))

import verify  # noqa: E402  # pyright: ignore[reportMissingImports]


def files(name):
    return sorted((FIXTURES / name).glob("*.md"))


class MarkdownChecks(unittest.TestCase):
    def test_lint_rejects_skipped_heading_level(self):
        failures = verify.check_lint(ROOT, files("lint-fail"))
        self.assertTrue(any("MD001" in line for line in failures), failures)

    def test_links_reject_missing_target(self):
        failures = verify.check_links(FIXTURES / "broken-link", files("broken-link"))
        self.assertEqual(failures, ["README.md: broken link does-not-exist.md"])

    def test_links_parse_every_link_form(self):
        failures = verify.check_links(FIXTURES / "link-forms", files("link-forms"))
        self.assertEqual(
            sorted(failures),
            sorted([
                "README.md: broken link gone-titled.md",
                "README.md: broken link gone spaced.md",
                "README.md: link leaves the repository ../../../../../../etc/hosts",
                "README.md: broken link gone-ref.md",
            ]),
        )

    def test_doc_refs_reject_missing_and_truncated_references(self):
        failures = verify.check_doc_refs(FIXTURES / "dangling-ref", files("dangling-ref"))
        self.assertEqual(
            failures,
            ["README.md: dangling reference `docs/99-missing`", "TRUNCATED.md: dangling reference `docs/0`"],
        )

    def test_fixtures_are_excluded_from_the_repository_scan(self):
        self.assertFalse(any("fixtures" in p.parts for p in verify.markdown_files(ROOT)))


class LockAndGradeChecks(unittest.TestCase):
    def test_lock_rejects_malformed_entries(self):
        failures = verify.check_lock(FIXTURES / "lock-malformed", [])
        for expected in [
            "short-sha: pin is not a valid git-sha",
            "short-sha: source_url must be https://github.com/short-sha",
            "short-sha: permissions missing or not str",
            "hosted-with-pin: ships_hooks missing or not bool",
            "hosted-with-pin: unknown status 'enabled-everywhere'",
            "hosted-with-pin: a hosted service has no pin and an https endpoint",
        ]:
            self.assertIn(expected, failures)

    def test_lock_rejects_entry_that_is_not_a_table(self):
        self.assertEqual(
            verify.check_lock(FIXTURES / "lock-not-table", []),
            ["third-party.lock.toml: entry 0 is not a table"],
        )

    def test_lock_rejects_unapproved_mod_and_unknown_field(self):
        entry = verify.tomllib.loads((FIXTURES / "clean" / "third-party.lock.toml").read_text())["upstream"][0]
        entry.update(ships_mods=True, extra="x")
        failures = verify.lock_entry_failures(entry)
        self.assertIn("example/repo: unknown field extra", failures)
        self.assertIn("example/repo: ships a mod, so its status must be rejected (no by-name approval is recorded)", failures)

    def test_lock_rejects_blank_fields_wrong_types_and_list_values(self):
        entry = verify.tomllib.loads((FIXTURES / "clean" / "third-party.lock.toml").read_text())["upstream"][0]
        entry.update(permissions="", reviewer=" ", status=["pilot"],
                     last_evaluated=verify.datetime.datetime(2026, 11, 17, 9, 0))
        failures = verify.lock_entry_failures(entry)
        self.assertIn("example/repo: permissions is blank", failures)
        self.assertIn("example/repo: reviewer is blank", failures)
        self.assertIn("example/repo: unknown status ['pilot']", failures)
        self.assertIn("example/repo: last_evaluated missing or not date", failures)

    def test_lock_rejects_boolean_schema_version(self, tmp=FIXTURES / "lock-bool-schema"):
        self.assertEqual(verify.check_lock(tmp, []), ["third-party.lock.toml: schema_version must be 1"])

    def test_lock_missing_file_fails(self):
        self.assertEqual(verify.check_lock(FIXTURES / "broken-link", []), ["third-party.lock.toml is missing"])

    def test_repository_lock_is_valid(self):
        self.assertEqual(verify.check_lock(ROOT, []), [])

    def test_grade_rejects_unknown_value(self):
        failures = verify.check_grade(FIXTURES / "grade-invalid", [])
        self.assertEqual(len(failures), 1)
        self.assertIn("enforced-ish", failures[0])

    def test_grade_missing_manifest_fails(self):
        self.assertEqual(
            verify.check_grade(FIXTURES / "broken-link", []),
            ["aek.yaml is missing, so the adoption grade is undeclared"],
        )

    def test_import_paths_reject_every_shadowing_form(self):
        failures = verify.check_import_paths(FIXTURES / "shadowing", [])
        self.assertEqual(
            failures,
            [
                "tests/tomllib: not allowed on the import path",
                "tests/tomllib.py: not allowed on the import path",
                "tests/tomllib.pyc: not allowed on the import path",
                "scripts/extra.py: not allowed on the import path",
            ],
        )

    def test_committed_bytecode_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp)
            cache = repo / "tests" / "__pycache__"
            cache.mkdir(parents=True)
            (cache / "test_verify.cpython-312.pyc").write_bytes(b"not real bytecode")
            hidden = repo / "tests" / "fixtures" / "__pycache__"
            hidden.mkdir(parents=True)
            (hidden / "__init__.cpython-312.pyc").write_bytes(b"not real bytecode")
            (repo / "scripts").mkdir()
            (repo / "scripts" / "loose.pyo").write_bytes(b"not real bytecode")
            subprocess.run(["git", "-C", tmp, "init", "-q"], check=True)
            subprocess.run(["git", "-C", tmp, "add", "-f", "."], check=True)
            self.assertEqual(
                verify.check_tracked_bytecode(repo, []),
                [
                    "scripts/loose.pyo: committed bytecode is not allowed",
                    "tests/__pycache__/test_verify.cpython-312.pyc: committed bytecode is not allowed",
                    "tests/fixtures/__pycache__/__init__.cpython-312.pyc: committed bytecode is not allowed",
                ],
            )

    def test_bytecode_check_fails_closed_outside_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(
                verify.check_tracked_bytecode(pathlib.Path(tmp), []),
                ["cannot list tracked files with git, so committed bytecode cannot be ruled out"],
            )

    def test_repository_has_no_committed_bytecode(self):
        self.assertEqual(verify.check_tracked_bytecode(ROOT, []), [])

    def test_repository_import_paths_are_clean(self):
        self.assertEqual(verify.check_import_paths(ROOT, []), [])

    def test_repository_declares_advisory(self):
        self.assertEqual(verify.GRADE.findall((ROOT / "aek.yaml").read_text()), ["advisory"])


class SkillChecks(unittest.TestCase):
    def test_each_invalid_skill_fails_for_its_reason(self):
        failures = verify.check_skills(FIXTURES / "skills-invalid", [])
        expected = [
            "skills/extra-key: non-standard frontmatter key when_to_use",
            "skills/missing-heading: missing heading ## Permissions",
            "skills/no-evals: evals/ has no Markdown case file",
            "skills/fenced-headings: missing heading ## Permissions",
            "skills/wrong-level: missing heading ## Steps",
            "skills/nested-fence: missing heading ## Permissions",
            "skills/tilde-fence: missing heading ## Permissions",
            "skills/indented-fence: missing heading ## Permissions",
            "skills/unclosed-comment: missing heading ## Permissions",
            "skills/gitkeep-evals: evals/ has no Markdown case file",
        ]
        for line in expected:
            self.assertIn(line, failures)
        by_skill = {line.split(":", 1)[0] for line in failures}
        self.assertEqual(by_skill, {f"skills/{n}" for n in
                                    ["extra-key", "fenced-headings", "gitkeep-evals", "indented-fence", "missing-heading",
                                     "name-mismatch", "nested-fence", "no-evals", "oversize-description",
                                     "tilde-fence", "unclosed-comment", "wrong-level"]})
        self.assertTrue(any("skills/name-mismatch: skills-ref:" in f and "must match skill name" in f for f in failures))
        self.assertTrue(any("skills/oversize-description: skills-ref:" in f and "1024 character limit" in f for f in failures))
        self.assertTrue(any("skills/extra-key: skills-ref:" in f and "Unexpected fields" in f for f in failures))

    def test_lock_cooldown_rejects_a_package_newer_than_the_cutoff(self):
        self.assertEqual(
            verify.check_lock_cooldown(FIXTURES / "lock-too-new", []),
            [
                "new-pkg 1.0: uploaded 2026-11-06T13:00:00+00:00, after 2026-11-03T00:00:00+00:00",
                "sub-second 1.0: uploaded 2026-11-03T00:00:00.900000+00:00, after 2026-11-03T00:00:00+00:00",
            ],
        )

    def test_lock_cooldown_rejects_undated_url_and_unpinned_git_sources(self):
        self.assertEqual(
            verify.check_lock_cooldown(FIXTURES / "lock-bad-sources", []),
            [
                "undated 1.0: a registry file has no valid upload-time",
                "direct-url 1.0: source ['url'] is not allowed",
                "moved-git 0.1.0: git source does not match its pin in third-party.lock.toml",
                "other-index 1.0: registry https://example.invalid/simple is not PyPI",
                "other-index 1.0: files not served from files.pythonhosted.org",
            ],
        )

    def test_repository_lock_meets_the_cutoff(self):
        self.assertEqual(verify.check_lock_cooldown(ROOT, []), [])

    def test_missing_skills_folder_fails(self):
        self.assertEqual(verify.check_skills(FIXTURES / "broken-link", []), ["skills/ has no skill folders"])

    def test_repository_skills_meet_the_contract(self):
        self.assertEqual(verify.check_skills(ROOT, []), [])


class RoleChecks(unittest.TestCase):
    def test_each_invalid_role_fails_for_its_reason(self):
        self.assertEqual(
            verify.check_roles(FIXTURES / "roles-invalid", []),
            [
                ".claude/agents/edits.md: tools beyond Glob, Grep, Read: Edit",
                ".claude/agents/list-form.md: no tools list, so the role inherits every tool",
                ".claude/agents/no-tools.md: no tools list, so the role inherits every tool",
                ".claude/agents/shell.md: tools beyond Glob, Grep, Read: Bash",
            ],
        )

    def test_missing_roles_fail(self):
        self.assertEqual(verify.check_roles(FIXTURES / "broken-link", []), [".claude/agents/ has no role files"])

    def test_repository_roles_are_read_only(self):
        self.assertEqual(verify.check_roles(ROOT, []), [])


class ClaudeChecks(unittest.TestCase):
    def test_version_below_the_minimum_is_refused(self):
        self.assertEqual(verify.claude_version_failures("2.1.323 (Claude Code)\n"),
                         ["Claude Code 2.1.323 is older than the required 2.1.324"])
        self.assertEqual(verify.claude_version_failures("1.9.999 (Claude Code)"),
                         ["Claude Code 1.9.999 is older than the required 2.1.324"])

    def test_minimum_and_newer_versions_pass(self):
        for text in ("2.1.324 (Claude Code)", "2.1.326 (Claude Code)\n", "2.2.0 (Claude Code)", "3.0.0 (Claude Code)"):
            self.assertEqual(verify.claude_version_failures(text), [], text)

    def test_unrecognised_version_text_fails(self):
        for text in ("", "2.1 (Claude Code)", "2.1.324-beta (Claude Code)", "2.1.324"):
            self.assertEqual(len(verify.claude_version_failures(text)), 1, text)

    def test_plugin_report_fails_on_errors_unexpected_warnings_and_no_success(self):
        expected_path, expected_message = verify.EXPECTED_WARNING
        report = {
            "success": True,
            "manifest": {"errors": [], "warnings": [{"path": "name", "message": "not kebab-case"}]},
            "contents": [{"errors": ["Path not found"],
                          "warnings": [{"path": expected_path, "message": expected_message}]}],
        }
        self.assertEqual(verify.plugin_report_failures(report),
                         ["plugin validate warning: name: not kebab-case", "plugin validate error: Path not found"])
        self.assertEqual(verify.plugin_report_failures({"success": False}),
                         ["claude plugin validate did not report success"])
        self.assertEqual(verify.plugin_report_failures([]), ["claude plugin validate did not report success"])
        self.assertEqual(verify.plugin_report_failures({"success": True, "manifest": None}),
                         ["claude plugin validate returned an unreadable result"])

    def test_only_the_expected_warning_is_tolerated(self):
        expected_path, expected_message = verify.EXPECTED_WARNING
        report = {"success": True, "manifest": {"errors": [], "warnings": []},
                  "contents": [{"errors": [], "warnings": [{"path": expected_path, "message": expected_message}]}]}
        self.assertEqual(verify.plugin_report_failures(report), [])
        report["contents"][0]["warnings"][0]["message"] += " changed"
        self.assertEqual(len(verify.plugin_report_failures(report)), 1)


class DossierChecks(unittest.TestCase):
    def test_each_invalid_dossier_fails_for_its_reason(self):
        self.assertEqual(
            verify.check_dossiers(FIXTURES / "dossiers-invalid", []),
            [
                "docs/tasks/BAD-ENTRY/STATE.json: approval 0 needs a known token and non-empty by, at and evidence",
                "docs/tasks/BAD-RESUME/STATE.json: history 4: blocked -> tests_defined is not an allowed transition",
                "docs/tasks/MISMATCH/STATE.json: state is 'implementing', but the history ends in 'design_proposed'",
                "docs/tasks/NO-APPROVAL/STATE.json: history 3: entering design_approved needs a design_approved approval entry",
                "docs/tasks/NO-TASK-MD: missing TASK.md",
                "docs/tasks/REOPEN/STATE.json: history 21: merged -> changes_requested is not an allowed transition",
                "docs/tasks/SKIP/STATE.json: history 1: draft -> design_approved is not an allowed transition",
                "docs/tasks/UNKNOWN/STATE.json: history 1: draft -> coding is not an allowed transition",
                "docs/tasks/CURRENT does not name a dossier",
            ],
        )

    def test_pause_resume_and_changes_requested_paths_pass(self):
        self.assertEqual(verify.check_dossiers(FIXTURES / "dossiers-valid", []), [])

    def test_repository_dossiers_are_valid(self):
        self.assertEqual(verify.check_dossiers(ROOT, []), [])


class CleanFixture(unittest.TestCase):
    def test_clean_fixture_passes_every_check(self):
        root = FIXTURES / "clean"
        for name, check in verify.CHECKS:
            with self.subTest(check=name):
                self.assertEqual(check(ROOT if name == "markdown lint" else root, files("clean")), [])


if __name__ == "__main__":
    unittest.main()
