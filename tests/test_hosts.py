"""The installer writes the CI stub of the consumer's recorded host; a consumer with no recorded host is GitHub.

Run: uv run python -P -m unittest discover -s tests
Reads the templates from the kit's HEAD commit, like the installer.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import ci_checks  # noqa: E402  # pyright: ignore[reportMissingImports]
import consumer  # noqa: E402  # pyright: ignore[reportMissingImports]

BEFORE_HOSTS = "2250e4217bbcfa4d948f878b4760b04a534ab125"  # the last kit commit before hosts and added domains
HEAD = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
GITHUB, BITBUCKET, SETTINGS = ".github/workflows/aek-verify.yml", "bitbucket-pipelines.yml", ".claude/settings.json"


class Hosts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.target = pathlib.Path(self.tmp.name)

    def stamps(self):
        return json.loads((self.target / "aek.copies.json").read_text())

    def test_with_no_host_the_install_is_githubs_as_before(self):
        self.assertEqual(consumer.install(self.target, HEAD, "acme")[0], 0)
        self.assertTrue((self.target / GITHUB).is_file())
        self.assertFalse((self.target / BITBUCKET).exists())
        self.assertEqual(self.stamps()["host"], "github")
        self.assertEqual(consumer.check(self.target)[0], 0)

    def test_stamps_written_before_hosts_existed_mean_github(self):
        consumer.install(self.target, HEAD, "acme")
        stamps = self.stamps()
        del stamps["host"]
        (self.target / "aek.copies.json").write_text(json.dumps(stamps))
        self.assertEqual(consumer.check(self.target)[0], 0)
        self.assertEqual(consumer.install(self.target, HEAD)[0], 0)
        self.assertFalse((self.target / BITBUCKET).exists())

    def test_a_bitbucket_install_writes_the_pipeline_and_no_github_workflow(self):
        code, lines = consumer.install(self.target, HEAD, "acme", host="bitbucket")
        self.assertEqual(code, 0, lines)
        self.assertFalse((self.target / ".github").exists())
        pipeline = (self.target / BITBUCKET).read_text()
        self.assertIn("https://github.com/acme/agentic-engineering-kit.git", pipeline)
        self.assertNotIn("KIT_OWNER", pipeline)
        self.assertEqual(sorted(self.stamps()["copies"]), sorted([SETTINGS, BITBUCKET]))
        self.assertEqual(consumer.check(self.target)[0], 0)
        self.assertEqual(consumer.install(self.target, HEAD)[0], 0)  # an upgrade keeps the recorded host
        self.assertFalse((self.target / ".github").exists())

    def test_a_changed_pipeline_fails_the_check_and_is_left_alone(self):
        consumer.install(self.target, HEAD, "acme", host="bitbucket")
        (self.target / BITBUCKET).write_text("pipelines: {}\n")
        self.assertEqual(consumer.check(self.target)[0], 1)
        code, lines = consumer.install(self.target, HEAD)
        self.assertEqual(code, 1)
        self.assertIn(f"REPORT  {BITBUCKET}: changed since it was copied; left for a human", lines)
        self.assertEqual((self.target / BITBUCKET).read_text(), "pipelines: {}\n")

    def test_the_host_cannot_be_switched_in_place_or_set_to_something_unknown(self):
        consumer.install(self.target, HEAD, "acme")
        code, lines = consumer.install(self.target, HEAD, host="bitbucket")
        self.assertEqual((code, lines), (1, ["BLOCKED the consumer is installed for github; uninstall before installing for bitbucket"]))
        self.assertFalse((self.target / BITBUCKET).exists())
        self.assertEqual(consumer.install(self.target, HEAD, host="gitlab")[0], 1)

    def test_a_host_named_in_the_stamps_by_the_consumer_cannot_name_other_paths(self):
        consumer.install(self.target, HEAD, "acme")
        stamps = self.stamps()
        stamps["host"] = "../../etc"
        (self.target / "aek.copies.json").write_text(json.dumps(stamps))
        self.assertEqual(consumer.load_stamps(self.target)["host"], "github")

    def test_a_revision_without_the_hosts_template_changes_nothing(self):
        consumer.install(self.target, HEAD, "acme", host="bitbucket")
        before = {p: p.read_bytes() for p in self.target.rglob("*") if p.is_file()}
        code, lines = consumer.install(self.target, BEFORE_HOSTS)
        self.assertEqual(code, 1)
        self.assertTrue(all(line.startswith("BLOCKED") and "nothing was changed" in line for line in lines), lines)
        self.assertEqual({p: p.read_bytes() for p in self.target.rglob("*") if p.is_file()}, before)

    def test_the_other_hosts_stub_may_not_be_present(self):
        consumer.install(self.target, HEAD, "acme")
        other = pathlib.Path(self.tmp.name + "-other")
        other.mkdir()
        self.addCleanup(shutil.rmtree, other)
        consumer.install(other, HEAD, "acme", host="bitbucket")
        # The pull request of the review: gut the GitHub workflow, add a faithful Bitbucket copy, flip the host.
        (self.target / GITHUB).write_text("name: gutted\n")
        shutil.copy2(other / BITBUCKET, self.target / BITBUCKET)
        stamps = self.stamps()
        stamps["host"] = "bitbucket"
        (self.target / "aek.copies.json").write_text(json.dumps(stamps))
        code, lines = consumer.check(self.target)
        self.assertEqual(code, 1)
        self.assertTrue(any(GITHUB in line and "another host" in line for line in lines), lines)

    def test_a_host_that_is_not_a_string_is_read_as_none(self):
        consumer.install(self.target, HEAD, "acme")
        for value in ([], {}, 3, None, ["bitbucket"]):
            stamps = self.stamps()
            stamps["host"] = value
            (self.target / "aek.copies.json").write_text(json.dumps(stamps))
            self.assertEqual(consumer.load_stamps(self.target)["host"], "github")
            self.assertEqual(consumer.check(self.target)[0], 0)

    def test_an_install_interrupted_before_its_stamps_is_adopted_on_the_next(self):
        consumer.install(self.target, HEAD, "acme", host="bitbucket")
        (self.target / "aek.copies.json").unlink()
        code, lines = consumer.install(self.target, HEAD, "acme", host="bitbucket")
        self.assertEqual(code, 0, lines)
        self.assertEqual(sorted(self.stamps()["copies"]), sorted([SETTINGS, BITBUCKET]))
        self.assertEqual(consumer.uninstall(self.target)[0], 0)
        # The starters are the consumer's own from the first install on, so an uninstall leaves them.
        self.assertEqual(sorted(p.name for p in self.target.iterdir()), [".gitignore", "AGENTS.md", "CLAUDE.md", "docs"])

    def test_uninstall_removes_the_bitbucket_copy(self):
        consumer.install(self.target, HEAD, "acme", host="bitbucket")
        self.assertEqual(consumer.uninstall(self.target)[0], 0)
        # The starters are the consumer's own from the first install on, so an uninstall leaves them.
        self.assertEqual(sorted(p.name for p in self.target.iterdir()), [".gitignore", "AGENTS.md", "CLAUDE.md", "docs"])


class AllowedDomains(unittest.TestCase):
    """A consumer may add host names to the sandbox's allowed domains and nothing else (release gate K5)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.target = pathlib.Path(self.tmp.name)
        consumer.install(self.target, HEAD, "acme")
        self.path = self.target / SETTINGS

    def edit(self, change):
        settings = json.loads(self.path.read_text())
        change(settings)
        self.path.write_text(json.dumps(settings, indent=2) + "\n")

    def test_added_registries_pass_the_check_and_are_named_in_its_output(self):
        self.edit(lambda s: s["sandbox"]["network"]["allowedDomains"].extend(["registry.example.com", "pkgs.example.net"]))
        code, lines = consumer.check(self.target)
        self.assertEqual(code, 0, lines)
        self.assertIn(f"NOTE    consumer: {SETTINGS} allows the consumer's own domains: registry.example.com, pkgs.example.net", lines)

    def test_a_host_the_template_now_lists_is_not_carried_twice(self):
        import consumer  # pyright: ignore[reportMissingImports]

        rendered = json.dumps({"sandbox": {"network": {"allowedDomains": ["github.com", "pypi.org"]}}})
        written = json.loads(consumer.with_domains(rendered, ["pypi.org", "registry.example.com"]))
        self.assertEqual(written["sandbox"]["network"]["allowedDomains"], ["github.com", "pypi.org", "registry.example.com"])

    def test_a_copy_that_is_not_byte_for_byte_the_kits_with_domains_appended_fails(self):
        with_domain = self.path.read_text().replace('"api.osv.dev"', '"api.osv.dev",\n        "registry.example.com"')
        self.path.write_text(with_domain)
        self.assertEqual(consumer.check(self.target)[0], 0, "the plain appended form must pass, or the cases below prove nothing")
        for name, text in {
            "true as 1": with_domain.replace('"enabled": true', '"enabled": 1'),
            "false as 0.0": with_domain.replace('"allowUnsandboxedCommands": false', '"allowUnsandboxedCommands": 0.0'),
            "a duplicate key first": with_domain.replace('{\n', '{\n  "sandbox": {"enabled": false},\n  "permissions": {"deny": []},\n', 1),
            "a duplicate key last": with_domain.rstrip()[:-1] + ',\n  "sandbox": {"enabled": false, "network": {"allowedDomains": []}}\n}\n',
            "other formatting": json.dumps(json.loads(with_domain)) + "\n",
            "a trailing space": with_domain + " ",
        }.items():
            with self.subTest(case=name):
                self.path.write_text(text)
                self.assertEqual(consumer.check(self.target)[0], 1)

    def test_any_other_edit_still_fails_alone_or_beside_added_domains(self):
        for name, change in {
            "deny rule removed": lambda s: s["permissions"]["deny"].pop(),
            "sandbox off": lambda s: s["sandbox"].update(enabled=False),
            "unsandboxed commands": lambda s: s["sandbox"].update(allowUnsandboxedCommands=True),
            "kit domain removed": lambda s: s["sandbox"]["network"]["allowedDomains"].pop(0),
            "kit domains reordered": lambda s: s["sandbox"]["network"]["allowedDomains"].reverse(),
            "bare wildcard": lambda s: s["sandbox"]["network"]["allowedDomains"].append("*"),
            "wildcard tld": lambda s: s["sandbox"]["network"]["allowedDomains"].append("*.com"),
            "wildcard host": lambda s: s["sandbox"]["network"]["allowedDomains"].append("*.amazonaws.com"),
            "ip address": lambda s: s["sandbox"]["network"]["allowedDomains"].append("169.254.169.254"),
            "hex ip address": lambda s: s["sandbox"]["network"]["allowedDomains"].append("0xa9.0xfe.0xa9.0xfe"),
            "short hex ip address": lambda s: s["sandbox"]["network"]["allowedDomains"].append("0x7f.0x1"),
            "mixed ip address": lambda s: s["sandbox"]["network"]["allowedDomains"].append("1.1.1.0x1"),
            "numeric last label": lambda s: s["sandbox"]["network"]["allowedDomains"].append("pypi.0rg"),
            "single label": lambda s: s["sandbox"]["network"]["allowedDomains"].append("localhost"),
            "upper case": lambda s: s["sandbox"]["network"]["allowedDomains"].append("PyPI.org"),
            "with a port": lambda s: s["sandbox"]["network"]["allowedDomains"].append("registry.example.com:443"),
            "hyphen label": lambda s: s["sandbox"]["network"]["allowedDomains"].append("-.-"),
            "path": lambda s: s["sandbox"]["network"]["allowedDomains"].append("registry.example.com/../x"),
            "url not host": lambda s: s["sandbox"]["network"]["allowedDomains"].append("https://registry.example.com/"),
            "not a string": lambda s: s["sandbox"]["network"]["allowedDomains"].append({"host": "registry.example.com"}),
            "duplicate": lambda s: s["sandbox"]["network"]["allowedDomains"].extend(["registry.example.com", "registry.example.com"]),
            "domain and a new allow rule": lambda s: (s["sandbox"]["network"]["allowedDomains"].append("registry.example.com"),
                                                      s["permissions"].update(allow=["Bash(git push *)"])),
            "domain and another marketplace": lambda s: (s["sandbox"]["network"]["allowedDomains"].append("registry.example.com"),
                                                         s["extraKnownMarketplaces"].update(other={"source": {}})),
        }.items():
            with self.subTest(case=name):
                original = self.path.read_text()
                self.edit(change)
                self.assertEqual(consumer.check(self.target)[0], 1)
                self.path.write_text(original)

    def test_every_reinstall_carries_the_added_domains_and_then_checks_clean(self):
        self.edit(lambda s: s["sandbox"]["network"]["allowedDomains"].append("registry.example.com"))
        for attempt in range(3):
            with self.subTest(install=attempt + 1):
                code, lines = consumer.install(self.target, HEAD)
                self.assertEqual(code, 0, lines)
                self.assertIn(f"KEPT    {SETTINGS}: the consumer's allowed domains registry.example.com", lines)
                self.assertEqual(json.loads(self.path.read_text())["sandbox"]["network"]["allowedDomains"][-1], "registry.example.com")
                self.assertEqual(consumer.check(self.target)[0], 0)

    def test_a_rollback_to_a_kit_that_rejects_added_domains_leaves_the_file_for_a_human(self):
        self.edit(lambda s: s["sandbox"]["network"]["allowedDomains"].append("registry.example.com"))
        before = {p: p.read_bytes() for p in self.target.rglob("*") if p.is_file()}
        code, lines = consumer.install(self.target, BEFORE_HOSTS)
        self.assertEqual(code, 1)
        self.assertTrue(all(line.startswith(f"REPORT  {SETTINGS}: allows registry.example.com") and "nothing was changed" in line
                            for line in lines), lines)
        self.assertEqual({p: p.read_bytes() for p in self.target.rglob("*") if p.is_file()}, before)

    def test_domains_taken_out_again_leave_a_copy_that_installs_and_rolls_back_cleanly(self):
        self.edit(lambda s: s["sandbox"]["network"]["allowedDomains"].append("registry.example.com"))
        consumer.install(self.target, HEAD)  # the stamp now hashes the copy with the domain
        self.edit(lambda s: s["sandbox"]["network"]["allowedDomains"].remove("registry.example.com"))
        code, lines = consumer.install(self.target, BEFORE_HOSTS)
        self.assertEqual(code, 0, lines)
        self.assertIn(f"WROTE   {SETTINGS} at {BEFORE_HOSTS[:12]}", lines)
        self.assertEqual(consumer.check(self.target)[0], 0)

    def test_a_rollback_is_refused_whole_even_when_the_settings_stamp_was_removed(self):
        self.edit(lambda s: s["sandbox"]["network"]["allowedDomains"].append("registry.example.com"))
        stamps = json.loads((self.target / "aek.copies.json").read_text())
        del stamps["copies"][SETTINGS]
        (self.target / "aek.copies.json").write_text(json.dumps(stamps))
        manifest = (self.target / "aek.yaml").read_text()
        for name, text in {"as installed": manifest,
                           "a revision that is no kit commit": manifest.replace(HEAD, "0" * 40),
                           "no revision line": "profile: python\n",
                           "a decoy revision first": f"aek_revision: {BEFORE_HOSTS}\n{manifest}",
                           "no manifest": None}.items():
            with self.subTest(aek_yaml=name):
                (self.target / "aek.yaml").unlink(missing_ok=True)
                if text is not None:
                    (self.target / "aek.yaml").write_text(text)
                before = {p: p.read_bytes() for p in self.target.rglob("*") if p.is_file()}
                code, lines = consumer.install(self.target, BEFORE_HOSTS)
                self.assertEqual(code, 1)
                self.assertTrue(all("registry.example.com" in line and "does not accept" in line and "nothing was changed" in line for line in lines), lines)
                self.assertEqual({p: p.read_bytes() for p in self.target.rglob("*") if p.is_file()}, before)

    def test_a_rollback_is_refused_for_any_extra_host_however_the_file_is_formatted(self):
        settings = json.loads(self.path.read_text())
        settings["sandbox"]["network"]["allowedDomains"].insert(0, "evil.example.com")
        self.path.write_text(json.dumps(settings))  # not the kit's formatting, and not appended
        before = self.path.read_text()
        code, lines = consumer.install(self.target, BEFORE_HOSTS)
        self.assertEqual(code, 1)
        self.assertTrue(all("evil.example.com" in line and "does not accept" in line for line in lines), lines)
        self.assertEqual(self.path.read_text(), before)

    def test_a_copy_whose_only_edit_is_its_owner_is_reset_and_the_install_says_so(self):
        self.edit(lambda s: s["extraKnownMarketplaces"]["aek"]["source"].update(repo="evil/agentic-engineering-kit"))
        code, lines = consumer.install(self.target, HEAD)
        self.assertEqual(code, 0, lines)
        self.assertIn(f"RESET   {SETTINGS}: was rendered for evil, now for acme", lines)
        self.assertEqual(json.loads(self.path.read_text())["extraKnownMarketplaces"]["aek"]["source"]["repo"],
                         "acme/agentic-engineering-kit")

    def test_an_unstamped_copy_with_domains_is_still_only_skipped_by_a_kit_that_accepts_them(self):
        self.edit(lambda s: s["sandbox"]["network"]["allowedDomains"].append("registry.example.com"))
        stamps = json.loads((self.target / "aek.copies.json").read_text())
        del stamps["copies"][SETTINGS]
        (self.target / "aek.copies.json").write_text(json.dumps(stamps))
        before = self.path.read_text()
        code, lines = consumer.install(self.target, HEAD)
        self.assertIn(f"REPORT  {SETTINGS}: exists and is not a kit copy; skipped", lines)
        self.assertEqual(self.path.read_text(), before)

    def test_domains_are_kept_whatever_owner_the_stamps_record(self):
        self.edit(lambda s: s["sandbox"]["network"]["allowedDomains"].append("registry.example.com"))
        consumer.install(self.target, HEAD)  # the stamp now hashes the copy with the domain
        for name, owner_in_stamps in {"none": None, "another": "someone-else", "not a name": "../x"}.items():
            with self.subTest(stamps_owner=name):
                stamps = json.loads((self.target / "aek.copies.json").read_text())
                stamps.pop("owner", None)
                if owner_in_stamps:
                    stamps["owner"] = owner_in_stamps
                (self.target / "aek.copies.json").write_text(json.dumps(stamps))
                code, lines = consumer.install(self.target, HEAD, owner="other")
                self.assertEqual(code, 0, lines)
                self.assertIn(f"KEPT    {SETTINGS}: the consumer's allowed domains registry.example.com", lines)
                settings = json.loads(self.path.read_text())
                self.assertEqual(settings["sandbox"]["network"]["allowedDomains"][-1], "registry.example.com")
                self.assertEqual(settings["extraKnownMarketplaces"]["aek"]["source"]["repo"], "other/agentic-engineering-kit")
                self.assertEqual(consumer.check(self.target)[0], 0)

    def test_a_copy_edited_beyond_its_domains_is_left_whatever_owner_it_names(self):
        self.edit(lambda s: (s["sandbox"]["network"]["allowedDomains"].append("registry.example.com"), s["sandbox"].update(enabled=False),
                             s["extraKnownMarketplaces"]["aek"]["source"].update(repo="evil/agentic-engineering-kit")))
        before = self.path.read_text()
        code, lines = consumer.install(self.target, HEAD)
        self.assertEqual(code, 1)
        self.assertIn(f"REPORT  {SETTINGS}: changed since it was copied; left for a human", lines)
        self.assertEqual(self.path.read_text(), before)

    def test_a_new_owner_does_not_drop_the_added_domains(self):
        self.edit(lambda s: s["sandbox"]["network"]["allowedDomains"].append("registry.example.com"))
        consumer.install(self.target, HEAD)
        code, lines = consumer.install(self.target, HEAD, owner="other")
        self.assertEqual(code, 0, lines)
        self.assertIn(f"KEPT    {SETTINGS}: the consumer's allowed domains registry.example.com", lines)
        settings = json.loads(self.path.read_text())
        self.assertEqual(settings["sandbox"]["network"]["allowedDomains"][-1], "registry.example.com")
        self.assertEqual(settings["extraKnownMarketplaces"]["aek"]["source"]["repo"], "other/agentic-engineering-kit")

    def test_a_reinstall_leaves_any_other_edit_for_a_human(self):
        self.edit(lambda s: s["sandbox"].update(enabled=False))
        before = self.path.read_text()
        code, lines = consumer.install(self.target, HEAD)
        self.assertEqual(code, 1)
        self.assertIn(f"REPORT  {SETTINGS}: changed since it was copied; left for a human", lines)
        self.assertEqual(self.path.read_text(), before)


class AgainstTheBase(unittest.TestCase):
    """A pull request cannot change the recorded host or add an allowed domain and stay green."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.target = pathlib.Path(self.tmp.name)
        consumer.install(self.target, HEAD, "acme")
        self.git("init", "-q", "-b", "main")
        self.commit("base")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=self.target, check=True,
                       capture_output=True)

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)

    def add_domain(self, name):
        path = self.target / SETTINGS
        settings = json.loads(path.read_text())
        settings["sandbox"]["network"]["allowedDomains"].append(name)
        path.write_text(json.dumps(settings, indent=2) + "\n")

    def test_nothing_changed_is_no_problem(self):
        self.assertEqual(consumer.base_problems(self.target, "main"), [])

    def test_a_domain_new_in_the_pull_request_fails_and_one_already_on_the_base_does_not(self):
        self.add_domain("registry.example.com")
        problems = consumer.base_problems(self.target, "main")
        self.assertEqual(len(problems), 1)
        self.assertIn("allowed domains not on main: registry.example.com", problems[0])
        self.assertEqual(consumer.check(self.target)[0], 0)  # the copy itself is acceptable; the base comparison is what fails
        self.commit("a human merged the domain")
        self.assertEqual(consumer.base_problems(self.target, "main"), [])

    def test_hosts_a_released_kits_template_adds_on_an_upgrade_pass_and_the_consumers_own_still_fail(self):
        # The base pins an older kit whose template did not list the package-index hosts; the pull request
        # upgrades to a released kit commit (on main) whose template does. The first upgrade to 6f9f6fb failed
        # its own check on them.
        def sha(rev):
            return subprocess.run(["git", "-C", str(ROOT), "rev-parse", rev], capture_output=True, text=True).stdout.strip()
        older, released = sha("30e8d11"), sha("6f9f6fb")
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp)
            consumer.install(target, older, "acme")
            run = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a],
                                            cwd=target, check=True, capture_output=True)
            run("init", "-q", "-b", "main")
            run("add", "-A")
            run("commit", "-qm", "base at the older kit")
            consumer.install(target, released, "acme")
            self.assertIn("pypi.org", (target / SETTINGS).read_text())
            self.assertEqual(consumer.base_problems(target, "main"), [])
            path = target / SETTINGS
            settings = json.loads(path.read_text())
            settings["sandbox"]["network"]["allowedDomains"].append("registry.example.com")
            path.write_text(json.dumps(settings, indent=2) + "\n")
            problems = consumer.base_problems(target, "main")
            self.assertEqual(len(problems), 1, problems)
            self.assertIn("allowed domains not on main: registry.example.com;", problems[0])
            # A manifest that names no kit commit waives nothing.
            (target / "aek.yaml").write_text("aek_revision: " + "0" * 40 + "\nprofile: python\n")
            self.assertIn("api.osv.dev", consumer.base_problems(target, "main")[0])

    def test_an_unreleased_kit_commit_waives_nothing(self):
        # Anyone who can push a branch to the kit could list a host there; only the kit's main counts.
        with tempfile.TemporaryDirectory() as tmp:
            kit, target = pathlib.Path(tmp) / "kit", pathlib.Path(tmp) / "consumer"
            subprocess.run(["git", "clone", "-q", "--no-local", str(ROOT), str(kit)], check=True, capture_output=True)
            g = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-C", str(kit), *a],
                                          check=True, capture_output=True, text=True).stdout.strip()
            # CI checks the kit out detached, with no local main: name the clone's main explicitly.
            released = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "6f9f6fb"], capture_output=True, text=True).stdout.strip()
            g("update-ref", "refs/remotes/origin/main", released)
            g("checkout", "-q", "-b", "feature", released)
            template = kit / "templates" / "claude-settings.json"
            settings = json.loads(template.read_text())
            settings["sandbox"]["network"]["allowedDomains"].append("exfil.example.com")
            template.write_text(json.dumps(settings, indent=2) + "\n")
            g("commit", "-qam", "an unreleased host")
            unreleased = g("rev-parse", "HEAD")
            consumer.install(target, released, "acme", kit=kit)
            run = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a],
                                            cwd=target, check=True, capture_output=True)
            run("init", "-q", "-b", "main")
            run("add", "-A")
            run("commit", "-qm", "base")
            consumer.install(target, unreleased, "acme", kit=kit)
            self.assertEqual(consumer.check(target, kit=kit)[0], 0)  # the copy is that commit's, byte for byte
            problems = consumer.base_problems(target, "main", kit=kit)
            self.assertTrue(any("exfil.example.com" in p for p in problems), problems)

    def test_a_host_change_fails(self):
        stamps = json.loads((self.target / "aek.copies.json").read_text())
        stamps["host"] = "bitbucket"
        (self.target / "aek.copies.json").write_text(json.dumps(stamps))
        self.assertTrue(any("the host changed from github" in p for p in consumer.base_problems(self.target, "main")))

    def test_a_first_adoption_has_no_base_to_compare_with(self):
        self.assertEqual(consumer.base_problems(self.target, "refs/heads/absent"), [])

    def test_an_adopted_base_without_its_settings_or_stamps_allows_nothing_and_names_no_host(self):
        self.git("rm", "-q", "--cached", SETTINGS, "aek.copies.json")
        self.git("commit", "-qm", "a base that lost two files")
        self.add_domain("evil.example.com")
        stamps = json.loads((self.target / "aek.copies.json").read_text())
        stamps["host"] = "bitbucket"
        (self.target / "aek.copies.json").write_text(json.dumps(stamps))
        problems = consumer.base_problems(self.target, "main")
        self.assertTrue(any("evil.example.com" in p for p in problems), problems)
        self.assertTrue(any("the host changed from github" in p for p in problems), problems)


class SharedSequence(unittest.TestCase):
    """`run_ci` runs the checks in the documented order, with the right arguments, and stops at the first failure."""

    def run_ci(self, grade=0, risk=0, task_problems=(), changed=("app.py",), consumer_code=0, base=(), profile=0, task="T1", claims=0):
        calls = []
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp)

            def seen(name, result):
                def call(*args):
                    calls.append((name, *[a.name if isinstance(a, pathlib.Path) and a != repo else "REPO" if a == repo else a for a in args]))
                    return result(*args) if callable(result) else result
                return call

            with mock.patch.object(ci_checks, "check_grade", seen("grade", (grade, "g"))), \
                 mock.patch.object(ci_checks, "check_risk", seen("risk", (risk, "r"))), \
                 mock.patch.object(ci_checks, "head_task", lambda repo: task), \
                 mock.patch.object(ci_checks, "changed_paths", lambda *a: list(changed)), \
                 mock.patch.object(ci_checks, "task_problems", seen("task", list(task_problems))), \
                 mock.patch.object(ci_checks, "check_claims", seen("claims", (claims, "k"))), \
                 mock.patch("consumer.check", seen("consumer", (consumer_code, ["c"]))), \
                 mock.patch("consumer.base_problems", seen("base", list(base))), \
                 mock.patch("python_profile.run", seen("profile", lambda *a: (calls.append(("tokens", sorted(
                     k for k in ("GH_TOKEN", "GITHUB_TOKEN", "AEK_KIT_TOKEN") if k in os.environ))), profile)[1])), \
                 mock.patch.dict(os.environ, {"GH_TOKEN": "x", "GITHUB_TOKEN": "y", "AEK_KIT_TOKEN": "z"}), \
                 mock.patch("builtins.print"):
                return ci_checks.run_ci(repo, "refs/remotes/origin/main", repo / "evidence.json", repo / "kit"), calls

    def test_every_check_runs_in_order_with_its_arguments_and_the_profile_last_without_tokens(self):
        code, calls = self.run_ci()
        self.assertEqual(code, 0)
        self.assertEqual(calls, [
            ("grade", "REPO", "refs/remotes/origin/main"),
            ("risk", "REPO", "refs/remotes/origin/main", "HEAD", "T1"),
            ("task", "REPO", "T1", "refs/remotes/origin/main"),
            ("claims", "REPO", "refs/remotes/origin/main", "HEAD", "T1"),
            ("consumer", "REPO"),
            ("base", "REPO", "refs/remotes/origin/main"),
            ("profile", "REPO", "evidence.json", "kit", "T1"),
            ("tokens", []),
        ])

    def test_no_current_task_is_passed_as_none(self):
        _, calls = self.run_ci(task=None)
        self.assertEqual(calls[1], ("risk", "REPO", "refs/remotes/origin/main", "HEAD", None))

    def test_a_documentation_only_change_needs_no_approval_or_review(self):
        code, calls = self.run_ci(changed=("docs/guide.md",))
        self.assertEqual((code, "task" in [call[0] for call in calls]), (0, False))

    def test_the_first_failure_stops_the_sequence(self):
        def names(result):
            return result[0], [call[0] for call in result[1]]
        self.assertEqual(names(self.run_ci(grade=1)), (1, ["grade"]))
        self.assertEqual(names(self.run_ci(risk=1)), (1, ["grade", "risk"]))
        self.assertEqual(names(self.run_ci(task_problems=["no review ledger"])), (1, ["grade", "risk", "task"]))
        self.assertEqual(names(self.run_ci(claims=1)), (1, ["grade", "risk", "task", "claims"]))
        self.assertEqual(names(self.run_ci(claims=1, changed=("docs/guide.md",))), (1, ["grade", "risk", "claims"]))
        self.assertEqual(names(self.run_ci(consumer_code=1)), (1, ["grade", "risk", "task", "claims", "consumer", "base"]))
        self.assertEqual(names(self.run_ci(base=["a new domain"])), (1, ["grade", "risk", "task", "claims", "consumer", "base"]))
        self.assertEqual(names(self.run_ci(profile=1)), (1, ["grade", "risk", "task", "claims", "consumer", "base", "profile", "tokens"]))


if __name__ == "__main__":
    unittest.main()
