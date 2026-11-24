"""Every CI template runs one shared command and downloads the tools the profile pins; the Go stub is the GitHub
stub with only the Go toolchain added, and the Python templates are as they were before the Go profile.

Run: uv run python -P -m unittest discover -s tests
"""
import pathlib
import re
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import go_profile  # noqa: E402  # pyright: ignore[reportMissingImports]
import python_profile  # noqa: E402  # pyright: ignore[reportMissingImports]

TEMPLATES = {name: (ROOT / "templates" / "ci" / name).read_text()
             for name in ("github-verify.yml", "bitbucket-pipelines.yml", "github-verify-go.yml")}
PROFILE = {"github-verify.yml": "python", "bitbucket-pipelines.yml": "python", "github-verify-go.yml": "go"}
VERIFY = re.compile(r"verify\.py\"?\s+(--[a-z-]+)")
BEFORE_GO = "6fa0dea6e09e5c6bfccd934a5169316c0119df7b"  # the last kit commit before the Go profile
SETUP_GO = re.compile(r"(?m)^      - uses: actions/setup-go@[0-9a-f]{40} # v\d+\.\d+\.\d+\n        with:\n"
                      r"          go-version-file: go\.mod\n          cache: false\n\n")


def code_of(text):
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))


class Templates(unittest.TestCase):
    def test_each_template_calls_verify_once_and_only_as_the_shared_ci_command(self):
        for name, text in TEMPLATES.items():
            code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
            self.assertEqual(VERIFY.findall(code), ["--ci"], name)
            for flag in (f"--profile {PROFILE[name]}", "--base-ref", "--target .", "--tools-project", "--evidence", "uv run --locked"):
                self.assertIn(flag, code, f"{name}: {flag}")

    def test_the_base_branch_is_always_named_by_its_full_ref(self):
        for name, text in TEMPLATES.items():
            code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
            self.assertNotRegex(code, r'"origin/\$', name)
            self.assertIn("refs/remotes/origin/$", code, name)

    def test_the_bitbucket_kit_checkout_is_outside_the_pull_requests_tree_and_the_token_is_dropped(self):
        bitbucket = TEMPLATES["bitbucket-pipelines.yml"]
        self.assertIn('kit="$work/aek-kit"', bitbucket)
        self.assertNotIn(".aek-kit", bitbucket)
        self.assertLess(bitbucket.index("unset AEK_KIT_TOKEN"), bitbucket.index("uv sync"))
        self.assertEqual(bitbucket.count("            - |"), 1)

    def test_each_template_downloads_exactly_the_pinned_tools_with_their_checksums(self):
        for name, text in TEMPLATES.items():
            for tool, pin in python_profile.PINS.items():
                self.assertIn(pin["linux_x64"]["url"], text, f"{name}: {tool}")
                self.assertIn(pin["linux_x64"]["sha256"], text, f"{name}: {tool}")
            self.assertEqual(len(re.findall(r"sha256sum --check --strict", text)), len(python_profile.PINS), name)

    def test_the_kit_is_checked_out_at_the_base_branchs_revision(self):
        self.assertIn("ref: ${{ steps.base.outputs.revision }}", TEMPLATES["github-verify.yml"])
        bitbucket = TEMPLATES["bitbucket-pipelines.yml"]
        self.assertIn('git show "$base:aek.yaml"', bitbucket)
        self.assertIn('git -C "$kit" checkout --quiet --detach "$revision"', bitbucket)

    def test_the_bitbucket_image_is_pinned_by_digest_and_the_token_is_never_in_a_url(self):
        bitbucket = TEMPLATES["bitbucket-pipelines.yml"]
        self.assertRegex(bitbucket, r"(?m)^image: \S+@sha256:[0-9a-f]{64}$")
        self.assertNotRegex(bitbucket, r"https://[^\s/]*\$")
        self.assertNotRegex(bitbucket, r"@github\.com")

    def test_the_python_templates_are_byte_for_byte_as_before_the_go_profile(self):
        for template in ("templates/ci/github-verify.yml", "templates/ci/bitbucket-pipelines.yml", "templates/claude-settings.json"):
            before = subprocess.run(["git", "-C", str(ROOT), "cat-file", "blob", f"{BEFORE_GO}:{template}"],
                                    capture_output=True, check=True).stdout
            self.assertEqual((ROOT / template).read_bytes(), before, template)

    def test_both_profiles_pin_the_same_scanners(self):
        self.assertEqual(go_profile.PINS, python_profile.PINS)
        self.assertEqual((ROOT / "profiles" / "go" / "tools.toml").read_text().split("[[tool]]", 1)[1],
                         (ROOT / "profiles" / "python" / "tools.toml").read_text().split("[[tool]]", 1)[1])

    def test_the_go_stub_is_the_github_stub_with_the_go_toolchain_added(self):
        python, go = code_of(TEMPLATES["github-verify.yml"]), code_of(TEMPLATES["github-verify-go.yml"])
        self.assertEqual(len(SETUP_GO.findall(go)), 1, "one actions/setup-go step, pinned by SHA, reading go.mod, no cache")
        self.assertLess(go.index("actions/setup-go@"), go.index("verify.py"))
        self.assertEqual(SETUP_GO.sub("", go), python.replace("--ci --profile python", "--ci --profile go"))

    def test_the_go_stub_pins_the_same_actions_as_the_kits_own_ci(self):
        kit_ci = (ROOT / ".github" / "workflows" / "verify.yml").read_text()
        uses = re.findall(r"(?m)^\s*- uses: (\S+ # \S+)$", TEMPLATES["github-verify-go.yml"])
        self.assertIn("actions/setup-go", " ".join(uses))
        for action in uses:
            self.assertIn(action, kit_ci)

    def test_the_kits_own_ci_runs_the_go_profile_on_the_reference_module(self):
        kit_ci = (ROOT / ".github" / "workflows" / "verify.yml").read_text()
        self.assertIn("go-version-file: examples/go-service/go.mod", kit_ci)
        self.assertIn("scripts/verify.py --profile go --target examples/go-service --evidence", kit_ci)
        self.assertLess(kit_ci.index("actions/setup-go@"), kit_ci.index("Unit tests"))
        # The suite takes about four minutes on a workstation; a CI runner can take twice that.
        self.assertGreaterEqual(int(re.search(r"timeout-minutes: (\d+)", kit_ci)[1]), 20)

    def test_both_templates_pin_the_same_uv(self):
        self.assertIn('version: "0.13.8"', TEMPLATES["github-verify.yml"])
        self.assertIn('version: "0.13.8"', TEMPLATES["github-verify-go.yml"])
        self.assertIn("uv==0.13.8", TEMPLATES["bitbucket-pipelines.yml"])


if __name__ == "__main__":
    unittest.main()
