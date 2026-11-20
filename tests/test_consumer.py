"""Consumer install, upgrade, rollback and uninstall (B11-1 to B11-4).

Run: uv run python -P -m unittest discover -s tests
"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import consumer  # noqa: E402  # pyright: ignore[reportMissingImports]

SETTINGS, WORKFLOW = ".claude/settings.json", ".github/workflows/aek-verify.yml"


def kit_revisions():
    """Two kit commits whose templates differ, so an upgrade has something to replace."""
    out = subprocess.run(["git", "-C", str(ROOT), "log", "--format=%H", "--", *consumer.COPIES.values()],
                         capture_output=True, text=True, check=True).stdout.split()
    return out[0], out[1]


class Consumer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.target = pathlib.Path(self.tmp.name)
        self.new, self.old = kit_revisions()

    def tearDown(self):
        self.tmp.cleanup()

    def test_install_pins_both_channels_and_never_writes_the_grade(self):
        code, lines = consumer.install(self.target, self.old, "acme")
        self.assertEqual(code, 0, lines)
        settings = json.loads((self.target / SETTINGS).read_text())
        self.assertEqual(settings["extraKnownMarketplaces"]["aek"]["source"],
                         {"source": "github", "repo": "acme/agentic-engineering-kit", "ref": self.old})
        manifest = (self.target / "aek.yaml").read_text()
        self.assertIn(f"aek_revision: {self.old}", manifest)
        self.assertNotRegex(manifest, r"(?m)^adoption_grade:")
        stamp = json.loads((self.target / "aek.copies.json").read_text())["copies"][SETTINGS]
        self.assertEqual(stamp["revision"], self.old)
        self.assertEqual(stamp["template"], "templates/claude-settings.json")
        self.assertEqual(consumer.check(self.target)[0], 0)

    def test_an_existing_file_is_untouched_and_reported(self):
        (self.target / WORKFLOW).parent.mkdir(parents=True)
        (self.target / WORKFLOW).write_text("mine\n")
        code, lines = consumer.install(self.target, self.old, "acme")
        self.assertEqual(code, 0)
        self.assertEqual((self.target / WORKFLOW).read_text(), "mine\n")
        self.assertIn(f"REPORT  {WORKFLOW}: exists and is not a kit copy; skipped", lines)
        self.assertNotIn(WORKFLOW, json.loads((self.target / "aek.copies.json").read_text())["copies"])
        self.assertTrue(any("the consumer's own" in p for p in consumer.check(self.target)[1]))

    def test_the_rendered_files_name_the_owner_and_leave_no_placeholder(self):
        consumer.install(self.target, self.new, "acme")
        workflow, settings = (self.target / WORKFLOW).read_text(), (self.target / SETTINGS).read_text()
        self.assertIn("repository: acme/agentic-engineering-kit", workflow)
        for text in (workflow, settings):
            self.assertNotIn("OWNER/agentic-engineering-kit", text)
            self.assertNotIn("KIT_REVISION", text)

    def test_rewritten_stamps_do_not_hide_a_changed_copy(self):
        consumer.install(self.target, self.old, "acme")
        settings = self.target / SETTINGS
        settings.write_text(settings.read_text().replace('"defaultMode": "default"', '"defaultMode": "acceptEdits"'))
        stamps = json.loads((self.target / "aek.copies.json").read_text())
        stamps["copies"][SETTINGS]["copy_sha256"] = consumer.sha256(settings.read_bytes())
        (self.target / "aek.copies.json").write_text(json.dumps(stamps))
        self.assertTrue(any(SETTINGS in p for p in consumer.check(self.target)[1]))
        del stamps["copies"][SETTINGS]
        (self.target / "aek.copies.json").write_text(json.dumps(stamps))
        self.assertEqual(consumer.check(self.target)[0], 1)

    def test_stamps_never_choose_what_uninstall_removes(self):
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        victim = pathlib.Path(outside.name) / "victim"
        victim.write_text("")
        consumer.install(self.target, self.old, "acme")
        stamps = json.loads((self.target / "aek.copies.json").read_text())
        empty = {"revision": self.old, "copy_sha256": consumer.sha256(b"")}
        stamps["copies"].update({str(victim): empty, f"../{pathlib.Path(outside.name).name}/victim": empty})
        (self.target / "aek.copies.json").write_text(json.dumps(stamps))
        consumer.uninstall(self.target)
        self.assertTrue(victim.exists())

    def test_upgrade_replaces_unmodified_copies_reports_modified_ones_and_rolls_back(self):
        consumer.install(self.target, self.old, "acme")
        (self.target / WORKFLOW).write_text((self.target / WORKFLOW).read_text() + "# mine\n")
        code, lines = consumer.install(self.target, self.new)
        self.assertEqual(code, 1)
        self.assertIn(f"REPORT  {WORKFLOW}: changed since it was copied; left for a human", lines)
        self.assertIn(self.new, (self.target / SETTINGS).read_text())
        code, problems = consumer.check(self.target)
        self.assertEqual(code, 1)
        self.assertIn(f"FAIL    consumer: {WORKFLOW}: not the kit's copy at {self.new[:12]} (changed, or the consumer's own)",
                      problems)
        (self.target / WORKFLOW).write_text((self.target / WORKFLOW).read_text().replace("# mine\n", ""))
        self.assertEqual(consumer.install(self.target, self.new)[0], 0)
        self.assertEqual(consumer.check(self.target)[0], 0)
        self.assertEqual(consumer.install(self.target, self.old)[0], 0)  # rollback
        self.assertIn(self.old, (self.target / SETTINGS).read_text())
        self.assertEqual(consumer.check(self.target)[0], 0)

    def test_a_channel_mismatch_fails(self):
        consumer.install(self.target, self.old, "acme")
        manifest = self.target / "aek.yaml"
        manifest.write_text(manifest.read_text().replace(self.old, self.new))
        code, problems = consumer.check(self.target)
        self.assertEqual(code, 1)
        self.assertTrue(any("the channels differ" in p for p in problems), problems)

    def test_bad_revisions_owners_and_symlinks_are_blocked(self):
        self.assertIn("not a commit", consumer.install(self.target, "f" * 40, "acme")[1][0])
        self.assertIn("--owner", consumer.install(self.target, self.old)[1][0])
        self.assertIn("--owner", consumer.install(self.target, self.old, "a/b")[1][0])
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        (self.target / ".claude").symlink_to(outside.name)
        code, lines = consumer.install(self.target, self.old, "acme")
        self.assertEqual(code, 1)
        self.assertIn("symlink", lines[0])
        self.assertEqual(list(pathlib.Path(outside.name).iterdir()), [])

    def test_uninstall_removes_kit_files_and_keeps_a_modified_copy(self):
        (self.target / "app.py").write_text("x = 1\n")
        consumer.install(self.target, self.old, "acme")
        (self.target / SETTINGS).write_text("{}\n")
        code, lines = consumer.uninstall(self.target)
        self.assertEqual(code, 1)
        self.assertIn(f"REPORT  {SETTINGS}: changed since it was copied; left for a human", lines)
        # The starters are the consumer's own, so they stay, whichever kit revision wrote them.
        left = sorted(p.relative_to(self.target).as_posix() for p in self.target.rglob("*") if p.is_file())
        self.assertEqual([name for name in left if name not in consumer.STARTERS], [SETTINGS, "app.py"])


if __name__ == "__main__":
    unittest.main()
