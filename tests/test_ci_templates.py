"""Both CI templates run one shared command and download the tools the profile pins.

Run: uv run python -P -m unittest discover -s tests
"""
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import python_profile  # noqa: E402  # pyright: ignore[reportMissingImports]

TEMPLATES = {name: (ROOT / "templates" / "ci" / name).read_text() for name in ("github-verify.yml", "bitbucket-pipelines.yml")}
VERIFY = re.compile(r"verify\.py\"?\s+(--[a-z-]+)")


class Templates(unittest.TestCase):
    def test_each_template_calls_verify_once_and_only_as_the_shared_ci_command(self):
        for name, text in TEMPLATES.items():
            code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
            self.assertEqual(VERIFY.findall(code), ["--ci"], name)
            for flag in ("--profile python", "--base-ref", "--target .", "--tools-project", "--evidence", "uv run --locked"):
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

    def test_both_templates_pin_the_same_uv(self):
        self.assertIn('version: "0.13.8"', TEMPLATES["github-verify.yml"])
        self.assertIn("uv==0.13.8", TEMPLATES["bitbucket-pipelines.yml"])


if __name__ == "__main__":
    unittest.main()
