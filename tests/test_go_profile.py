"""The Go profile (ADR-016): the reference service passes, each broken copy fails its own gate only, and a gate
with nothing to check or no tool is blocked. Also its selection in aek.yaml, its install and its CI dispatch.

Run: uv run python -P -m unittest discover -s tests
The GoProfile class needs `go` and `gofmt` on PATH and the pinned gitleaks and osv-scanner (`verify.py
--preflight --profile go`); without them it fails, unless AEK_ALLOW_SKIP=1 is set outside CI. The install tests
read the templates from the kit's HEAD commit, like the installer.
"""
import concurrent.futures
import json
import os
import pathlib
import secrets
import shutil
import string
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import jsonschema

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import ci_checks  # noqa: E402  # pyright: ignore[reportMissingImports]
import consumer  # noqa: E402  # pyright: ignore[reportMissingImports]
import go_profile  # noqa: E402  # pyright: ignore[reportMissingImports]
import simplifier_parity  # noqa: E402  # pyright: ignore[reportMissingImports]

SERVICE = ROOT / "examples" / "go-service"
SCHEMA = json.loads((ROOT / "schemas" / "evidence.schema.json").read_text())
GATES = ["format", "vet", "secrets", "dependency audit", "tests"]
TOOLS = ["gofmt", "go", "gitleaks", "osv-scanner", "go"]
CLEAN = {**dict.fromkeys(GATES, "pass"), "dependency audit": "nothing_to_audit"}
HEAD = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
BEFORE_GO = "6fa0dea6e09e5c6bfccd934a5169316c0119df7b"  # the last kit commit before the Go profile
SETTINGS, GITHUB, BITBUCKET = ".claude/settings.json", ".github/workflows/aek-verify.yml", "bitbucket-pipelines.yml"


def require_go_and_pinned_tools():
    """These tests run the real toolchain and scanners. Without them they fail, with what to install. Only a run
    that sets AEK_ALLOW_SKIP=1 skips them instead, and never in CI: a green run means they ran."""
    code, lines = go_profile.preflight()
    missing = [f"{tool} is not installed" for tool in ("go", "gofmt") if not shutil.which(tool)]
    if code or missing:
        message = "; ".join(missing + [line.strip() for line in lines if not line.startswith("PASS")])
        if os.environ.get("AEK_ALLOW_SKIP") == "1" and not os.environ.get("CI"):
            raise unittest.SkipTest(message)
        raise RuntimeError(f"{message}. To skip these tests on a workstation, set AEK_ALLOW_SKIP=1")


def append(path, text):
    path.write_text(path.read_text() + text)


def break_format(target):
    append(target / "orders" / "orders.go", "\nfunc  Spaced( ) int { return 1 }\n")


def break_vet(target):
    # A self-assignment: `go vet` reports it, and the subset of vet that `go test` runs does not.
    append(target / "orders" / "orders.go", "\nfunc Same(n int) int {\n\tn = n\n\treturn n\n}\n")


def break_tests(target):
    path = target / "orders" / "orders.go"
    path.write_text(path.read_text().replace("unitPriceCents * quantity", "unitPriceCents + quantity"))


def add_a_data_race(target):
    (target / "orders" / "race_test.go").write_text(
        "package orders\n\nimport \"testing\"\n\nfunc TestCounter(t *testing.T) {\n\tcount := 0\n"
        "\tdone := make(chan bool)\n\tgo func() {\n\t\tcount++\n\t\tdone <- true\n\t}()\n\tcount++\n\t<-done\n"
        "\tif count == 0 {\n\t\tt.Fatal(\"no count\")\n\t}\n}\n")


def plant_secret(target):
    # Generated here, never committed: a string shaped like a GitHub token.
    token = "ghp_" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(36))
    (target / "deploy.env").write_text(f"GITHUB_TOKEN={token}\n")


def remove_go_mod(target):
    (target / "go.mod").unlink()


def remove_tests(target):
    for path in target.rglob("*_test.go"):
        path.unlink()


def add_a_nested_module(target):
    # `./...` stops at a folder with its own go.mod, so its code would be neither vetted nor tested.
    (target / "tools").mkdir()
    (target / "tools" / "go.mod").write_text("module example.com/tools\n\ngo 1.22\n")
    (target / "tools" / "tools.go").write_text("package tools\n\nfunc Same(n int) int {\n\tn = n\n\treturn n\n}\n")


def require_a_newer_go(target):
    path = target / "go.mod"
    path.write_text(path.read_text().replace("go 1.26", "go 1.99"))


def tag_the_only_tests(target):
    # Built only with `-tags integration`: `go test ./...` compiles the package, runs no test and exits 0.
    path = target / "orders" / "orders_test.go"
    path.write_text("//go:build integration\n\n" + path.read_text())


def skip_every_test(target):
    path = target / "orders" / "orders_test.go"
    path.write_text(path.read_text().replace("(t *testing.T) {\n", "(t *testing.T) {\n\tt.Skip(\"later\")\n"))


def skip_every_subtest(target):
    # The suite's own test passes, but every subtest inside it skips: nothing was tested.
    (target / "orders" / "orders_test.go").write_text(
        "package orders\n\nimport \"testing\"\n\nfunc TestSuite(t *testing.T) {\n"
        "\tt.Run(\"total\", func(t *testing.T) { t.Skip(\"later\") })\n}\n")


def log_a_network_error_beside_a_failure(target):
    # A test's own output is not the go command's: a passing test that logs "dial tcp" must not turn a failure
    # beside it into an environment problem.
    break_tests(target)
    (target / "orders" / "log_test.go").write_text(
        "package orders\n\nimport \"testing\"\n\nfunc TestLogsANetworkError(t *testing.T) {\n"
        "\tt.Log(\"dial tcp 192.0.2.1:443: connect: no such host; x509: certificate signed by unknown authority\")\n}\n")


def exit_zero_after_a_failed_test(target):
    break_tests(target)
    (target / "orders" / "main_test.go").write_text(
        "package orders\n\nimport (\n\t\"os\"\n\t\"testing\"\n)\n\nfunc TestMain(m *testing.M) {\n\tm.Run()\n\tos.Exit(0)\n}\n")


def use_an_undefined_name_like_a_network_error(target):
    # A compiler diagnostic is the code's problem, whatever words it holds.
    append(target / "orders" / "orders.go", "\nvar _ = ErrForbidden\n")


def fail_in_testmain_with_a_network_message(target):
    (target / "orders" / "main_test.go").write_text(
        "package orders\n\nimport (\n\t\"log\"\n\t\"testing\"\n)\n\nfunc TestMain(m *testing.M) {\n"
        "\tlog.Fatalf(\"dial tcp 192.0.2.1:443: connect: no such host\")\n\tm.Run()\n}\n")


def add_a_package_whose_tests_never_run(target):
    # Another package's tests run; this one's TestMain exits before m.Run, so its test never runs.
    (target / "extra").mkdir()
    (target / "extra" / "extra_test.go").write_text(
        "package extra\n\nimport (\n\t\"os\"\n\t\"testing\"\n)\n\nfunc TestMain(m *testing.M) { os.Exit(0) }\n\n"
        "func TestNothing(t *testing.T) {}\n")


def skip_a_slashed_subtest(target):
    # t.Run("a/b", ...) names the subtest TestSuite/a/b: TestSuite is still its parent.
    (target / "orders" / "orders_test.go").write_text(
        "package orders\n\nimport \"testing\"\n\nfunc TestSuite(t *testing.T) {\n"
        "\tt.Run(\"a/b\", func(t *testing.T) { t.Skip(\"later\") })\n}\n")


def log_a_next_line_character(target):
    # U+0085 is a line break to str.splitlines, not to go test -json, which ends its events with "\n" only.
    (target / "orders" / "nel_test.go").write_text(
        "package orders\n\nimport \"testing\"\n\nfunc TestNEL(t *testing.T) {\n\tt.Log(\"a\\u0085b\")\n}\n")


def hide_unformatted_code_where_go_does_not_look(target):
    # The go command skips vendor/ and testdata/, so the format gate leaves them out too.
    for folder in ("vendor/example.com/dep", "orders/testdata"):
        (target / folder).mkdir(parents=True)
        (target / folder / "x.go").write_text("package  x\nfunc  F( ) {}\n")


def put_every_package_under_testdata(target):
    shutil.move(target / "orders", target / "testdata")
    (target / "testdata" / "keep.txt").write_text("")


CASES = {
    "clean": (lambda target: None, None),
    "format": (break_format, "format"),
    "vet": (break_vet, "vet"),
    "test": (break_tests, "tests"),
    "data race": (add_a_data_race, "tests"),
    "secret": (plant_secret, "secrets"),
}
EXTRA = {"no go.mod": remove_go_mod, "no tests": remove_tests, "nested module": add_a_nested_module,
         "newer go": require_a_newer_go, "tagged tests": tag_the_only_tests, "skipped tests": skip_every_test,
         "vendor and testdata": hide_unformatted_code_where_go_does_not_look,
         "no packages": put_every_package_under_testdata, "skipped subtests": skip_every_subtest,
         "logged network error": log_a_network_error_beside_a_failure, "TestMain exits 0": exit_zero_after_a_failed_test,
         "undefined ErrForbidden": use_an_undefined_name_like_a_network_error,
         "TestMain fatal": fail_in_testmain_with_a_network_message, "idle package": add_a_package_whose_tests_never_run,
         "slashed subtest": skip_a_slashed_subtest, "next line": log_a_next_line_character}


def run_profile(target, evidence, *extra, env=None):
    result = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "verify.py"), "--profile", "go",
                             "--target", str(target), "--evidence", str(evidence), *extra],
                            capture_output=True, text=True, env=env)
    records = json.loads(evidence.read_text())["records"] if evidence.exists() else []
    return result, {gate: record["status"] for gate, record in zip(GATES, records)}, records


def copy_service(target):
    shutil.copytree(SERVICE, target)
    return target


class GoProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_go_and_pinned_tools()
        cls.tmp = tempfile.TemporaryDirectory()
        work = pathlib.Path(cls.tmp.name)

        def one(item):
            name, mutate = item
            target = copy_service(work / name.replace(" ", "-").replace(".", ""))
            mutate(target)
            return name, run_profile(target, work / f"{target.name}.json")

        with concurrent.futures.ThreadPoolExecutor() as pool:
            cls.runs = dict(pool.map(one, {**{n: m for n, (m, _) in CASES.items()}, **EXTRA}.items()))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_reference_service_passes_every_gate(self):
        result, statuses, records = self.runs["clean"]
        self.assertEqual(statuses, CLEAN, result.stdout + result.stderr)
        self.assertEqual(result.returncode, 0)
        self.assertEqual([r["tool"] for r in records], TOOLS)
        self.assertEqual({r["profile"] for r in records}, {"go"})
        self.assertEqual(records[4]["command"], "go test -race -count=1 -timeout=15m -json ./...")
        self.assertRegex(records[0]["environment"], r"; go1\.\d+")
        for record in (records[0], records[1], records[4]):
            self.assertRegex(record["notes"], r"GOVERSION=go1\.\d+.*, GOROOT=\S+", record["tool"])

    def test_the_tests_gate_timeout_fits_inside_the_go_stubs_job(self):
        # Phase 15: with wd = max(5s, timeout/10), the go command's backup signals at timeout + max(1m, wd) and
        # force-closes wd later; 2 * max(1, timeout/10) is exact from 10m and an overestimate below. That worst
        # case per binary must leave a margin inside the stub's job for checkout, setup and the earlier gates, or
        # a hung test ends as a cancelled job with no evidence.
        argv = dict((name, argv) for name, _, argv in go_profile.gates(ROOT, []))["tests"]
        (flag,) = [a for a in argv if a.startswith("-timeout=")]
        self.assertRegex(flag, r"^-timeout=\d+m$")
        timeout = int(flag[len("-timeout="):-1])
        stub = (ROOT / "templates" / "ci" / "github-verify-go.yml").read_text(encoding="utf-8")
        (limit,) = [int(line.split(":")[1]) for line in stub.splitlines() if line.strip().startswith("timeout-minutes:")]
        margin = 2  # minutes; 16m would leave 0.8 and fail
        self.assertLessEqual(timeout + 2 * max(1, timeout / 10), limit - margin)

    def test_each_broken_copy_fails_its_own_gate_only(self):
        for name, (_, gate) in CASES.items():
            if gate is None:
                continue
            with self.subTest(case=name):
                result, statuses, _ = self.runs[name]
                self.assertEqual(statuses, {**CLEAN, gate: "fail"}, result.stdout + result.stderr)
                self.assertEqual(result.returncode, 1)

    def test_a_data_race_is_what_fails_the_tests(self):
        result, _, _ = self.runs["data race"]
        self.assertIn("DATA RACE", result.stdout)

    def test_gofmt_is_given_every_go_file_by_name(self):
        _, _, records = self.runs["format"]
        self.assertEqual(records[0]["command"], "gofmt -l -d <2 files>")
        self.assertIn("orders.go", records[0]["notes"] + self.runs["format"][0].stdout)

    def test_no_go_mod_is_blocked_never_pass(self):
        result, statuses, records = self.runs["no go.mod"]
        self.assertEqual(result.returncode, 1)
        self.assertEqual(statuses, {**dict.fromkeys(GATES, "blocked"), "secrets": "pass"}, result.stdout + result.stderr)
        self.assertTrue(records[1]["notes"].startswith("the target has no go.mod"), records[1]["notes"])

    def test_no_test_file_blocks_the_tests(self):
        result, statuses, records = self.runs["no tests"]
        self.assertEqual(statuses, {**CLEAN, "tests": "blocked"}, result.stdout + result.stderr)
        self.assertTrue(records[4]["notes"].startswith("the target has no _test.go file"), records[4]["notes"])

    def test_a_nested_module_blocks_vet_and_tests(self):
        result, statuses, records = self.runs["nested module"]
        # gofmt is given the nested module's file by name, so the format gate still covers it.
        self.assertEqual(statuses, {**CLEAN, "vet": "blocked", "tests": "blocked"}, result.stdout + result.stderr)
        self.assertIn("./tools/go.mod", records[1]["notes"])

    def test_go_mod_cannot_make_the_gates_fetch_another_toolchain(self):
        # A Go older than go.mod needs is the environment's problem, not the code's: blocked, not fail.
        result, statuses, records = self.runs["newer go"]
        self.assertEqual((statuses["vet"], statuses["tests"]), ("blocked", "blocked"), result.stdout + result.stderr)
        self.assertEqual((records[1]["exit_code"], records[4]["exit_code"]), (None, None))
        self.assertIn("GOTOOLCHAIN=local", records[1]["notes"])

    def test_a_run_in_which_no_test_ran_is_blocked_never_pass(self):
        for case in ("tagged tests", "skipped tests", "skipped subtests", "slashed subtest"):
            with self.subTest(case=case):
                result, statuses, records = self.runs[case]
                self.assertEqual(statuses, {**CLEAN, "tests": "blocked"}, result.stdout + result.stderr)
                self.assertTrue(records[4]["notes"].startswith("no test ran"), records[4]["notes"])

    def test_a_tests_output_never_reads_as_the_environment(self):
        result, statuses, records = self.runs["logged network error"]
        self.assertEqual(statuses, {**CLEAN, "tests": "fail"}, result.stdout + result.stderr)
        self.assertEqual(records[4]["exit_code"], 1)

    def test_a_failed_test_fails_the_gate_even_when_the_binary_exits_0(self):
        result, statuses, records = self.runs["TestMain exits 0"]
        self.assertEqual(statuses, {**CLEAN, "tests": "fail"}, result.stdout + result.stderr)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(records[4]["exit_code"], 1)
        self.assertIn("go exited 0", records[4]["notes"])

    def test_a_compiler_diagnostic_is_the_codes_failure_whatever_it_says(self):
        result, statuses, records = self.runs["undefined ErrForbidden"]
        self.assertEqual(statuses, {**CLEAN, "vet": "fail", "tests": "fail"}, result.stdout + result.stderr)
        self.assertIn("ErrForbidden", records[1]["notes"] + result.stdout)

    def test_a_package_that_fails_with_no_failed_test_fails_and_is_named(self):
        # The test binary's own output (a TestMain that dies before m.Run) is the code's, not the go command's.
        result, statuses, records = self.runs["TestMain fatal"]
        self.assertEqual(statuses, {**CLEAN, "tests": "fail"}, result.stdout + result.stderr)
        self.assertIn("example.com/goservice/orders", records[4]["notes"])
        self.assertIn("dial tcp 192.0.2.1:443", result.stdout)

    def test_a_package_whose_tests_never_ran_blocks_the_tests_even_when_others_ran(self):
        result, statuses, records = self.runs["idle package"]
        self.assertEqual(statuses, {**CLEAN, "tests": "blocked"}, result.stdout + result.stderr)
        self.assertIn("example.com/goservice/extra", records[4]["notes"])
        self.assertNotIn("example.com/goservice/orders", records[4]["notes"])

    def test_go_test_json_is_split_on_newlines_only(self):
        result, statuses, _ = self.runs["next line"]
        self.assertEqual(statuses, CLEAN, result.stdout + result.stderr)
        report = go_profile.TestReport(b'{"Action":"output","Package":"p","Test":"T","Output":"a\xc2\x85b\\n"}\n'
                                       b'{"Action":"pass","Package":"p","Test":"T"}\n{"Action":"pass","Package":"p"}\n')
        self.assertTrue(report.ran)
        self.assertEqual(report.idle, [])

    def test_the_failure_shown_is_the_failing_tests_and_the_note_names_them(self):
        result, _, records = self.runs["test"]
        self.assertIn("TestTotalCents", records[4]["notes"])
        self.assertIn("--- FAIL: TestTotalCents", result.stdout)
        self.assertNotIn("TestTotalCentsRefusesNoItems", result.stdout)

    def test_vendor_and_testdata_are_left_out_of_the_format_gate(self):
        result, statuses, records = self.runs["vendor and testdata"]
        self.assertEqual(statuses, CLEAN, result.stdout + result.stderr)
        self.assertEqual(records[0]["command"], "gofmt -l -d <2 files>")

    def test_packages_the_go_command_cannot_see_are_blocked(self):
        result, statuses, records = self.runs["no packages"]
        self.assertEqual((statuses["vet"], statuses["tests"]), ("blocked", "blocked"), result.stdout + result.stderr)
        self.assertIn("matched no packages", records[1]["notes"])

    def test_every_evidence_file_is_schema_valid(self):
        for name, (_, _, records) in self.runs.items():
            with self.subTest(case=name):
                jsonschema.validate({"schema_version": 1, "records": records}, SCHEMA)
                self.assertEqual([r["profile"] for r in records], ["go"] * 5)
                text = json.dumps(records)
                self.assertNotIn(str(ROOT), text)
                self.assertNotIn(str(pathlib.Path.home()), text)


def fake(folder, name, version):
    """A tool that prints `version`, and otherwise prints its arguments and exits 0."""
    path = folder / name
    path.write_text(f"#!/bin/sh\ncase \"$1\" in version|--version) echo '{name} version: {version}';; "
                    "*) echo \"$@\";; esac\n")
    path.chmod(0o755)
    return path


class ToolsOnPath(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = pathlib.Path(self.tmp.name)
        self.bin = self.work / "bin"
        self.bin.mkdir()
        for tool in ("git", "uv", "gitleaks"):
            if shutil.which(tool):
                (self.bin / tool).symlink_to(shutil.which(tool))
        # Only these tools: a distribution's Go in /usr/bin must not stand in for a missing one.
        self.env = {**os.environ, "PATH": str(self.bin)}

    def fake_go(self, gofmt):
        """A `go` that reports a GOROOT whose bin/gofmt is `gofmt` (bytes), and does nothing for anything else."""
        root = self.work / "goroot"
        (root / "bin").mkdir(parents=True)
        (root / "bin" / "gofmt").write_bytes(gofmt)
        (root / "bin" / "gofmt").chmod(0o755)
        (self.bin / "go").write_text(f"#!/bin/sh\ncase \"$1\" in env) printf 'go1.26.1\\n{root}\\n';; esac\n")
        (self.bin / "go").chmod(0o755)

    def test_go_missing_from_path_blocks_its_gates(self):
        result, statuses, records = run_profile(copy_service(self.work / "svc"), self.work / "e.json", env=self.env)
        self.assertEqual(result.returncode, 1)
        self.assertEqual({g: statuses[g] for g in ("format", "vet", "tests")}, dict.fromkeys(("format", "vet", "tests"), "blocked"))
        self.assertEqual([records[i]["notes"] for i in (0, 1, 4)],
                         ["go is not installed, so the gofmt of its GOROOT cannot be found", "go is not installed",
                          "go is not installed"])
        jsonschema.validate({"schema_version": 1, "records": records}, SCHEMA)

    def test_a_go_that_does_not_report_its_toolchain_runs_no_gate(self):
        (self.bin / "go").write_bytes(b"\x00\x01 not a program\n")
        (self.bin / "go").chmod(0o755)
        result, statuses, records = run_profile(copy_service(self.work / "svc"), self.work / "e.json", env=self.env)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual((statuses["format"], statuses["vet"], statuses["tests"]), ("blocked",) * 3)
        self.assertTrue(records[1]["notes"].startswith("go did not report its GOVERSION and GOROOT"), records[1]["notes"])
        self.assertEqual((records[1]["exit_code"], records[4]["exit_code"]), (None, None))
        jsonschema.validate({"schema_version": 1, "records": records}, SCHEMA)

    def test_a_gate_whose_program_cannot_start_is_blocked_and_the_evidence_is_written(self):
        self.fake_go(b"\x00\x01 not a program\n")
        result, statuses, records = run_profile(copy_service(self.work / "svc"), self.work / "e.json", env=self.env)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(statuses["format"], "blocked")
        self.assertIn("could not be started", records[0]["notes"])
        jsonschema.validate({"schema_version": 1, "records": records}, SCHEMA)

    def test_a_gofmt_batch_killed_by_a_signal_is_blocked_never_pass(self):
        self.fake_go(b"#!/bin/sh\nkill -KILL $$\n")
        result, statuses, records = run_profile(copy_service(self.work / "svc"), self.work / "e.json", env=self.env)
        self.assertEqual(statuses["format"], "blocked", result.stdout + result.stderr)
        self.assertIn("signal 9", records[0]["notes"])

    def test_preflight_reports_the_go_toolchain(self):
        def preflight(env):
            return subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "verify.py"), "--preflight", "--profile", "go"],
                                  capture_output=True, text=True, env=env)
        without = preflight(self.env)
        self.assertEqual(without.returncode, 1)
        self.assertIn("BLOCKED go is not installed", without.stdout)
        if shutil.which("go"):
            (self.bin / "go").symlink_to(shutil.which("go"))
            self.assertRegex(preflight(self.env).stdout, r"(?m)^PASS    go go1\.\d+.*GOROOT=\S+$")
            self.assertRegex(preflight(self.env).stdout, r"(?m)^PASS    gofmt \S+/bin/gofmt$")

    def test_a_module_with_requirements_is_audited_from_its_go_mod(self):
        fake(self.bin, "osv-scanner", go_profile.PINS["osv-scanner"]["version"])
        target = copy_service(self.work / "svc")
        append(target / "go.mod", "\nrequire example.com/dep v1.0.0\n")
        _, statuses, records = run_profile(target, self.work / "e.json", env=self.env)
        self.assertEqual(statuses["dependency audit"], "pass", records[3])
        self.assertEqual(records[3]["command"], "osv-scanner scan source --lockfile <target>/go.mod")

    def test_a_go_mod_without_requirements_has_nothing_to_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            mod = pathlib.Path(tmp) / "go.mod"
            mod.write_text("module example.com/x\n\ngo 1.22\n\n// require example.com/commented v1.0.0\n")
            self.assertTrue(go_profile.nothing_to_audit(mod))
            for text in ("require example.com/a v1.0.0\n", "require (\n\texample.com/a v1.0.0\n)\n"):
                mod.write_text(f"module example.com/x\n\ngo 1.22\n\n{text}")
                self.assertFalse(go_profile.nothing_to_audit(mod), text)


class GateEnvironment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_go_and_pinned_tools()

    def test_goflags_from_the_environment_cannot_make_the_tests_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = copy_service(pathlib.Path(tmp) / "svc")
            break_tests(target)
            env = {**os.environ, "GOFLAGS": "-run=^$"}
            result, statuses, _ = run_profile(target, pathlib.Path(tmp) / "e.json", env=env)
        self.assertEqual(statuses["tests"], "fail", result.stdout + result.stderr)

    def test_the_format_gate_runs_gofmt_in_batches_and_checks_every_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = copy_service(pathlib.Path(tmp) / "svc")
            many = target / "many"
            many.mkdir()
            for i in range(3000):
                (many / f"file_with_a_long_name_so_the_list_is_long_{i:05}.go").write_text("package many\n")
            (many / "zz_last.go").write_text("package  many\n")
            self.assertGreater(len(go_profile.batches(sorted(go_profile.in_scope(target, "*.go")))), 1)
            result, statuses, records = run_profile(target, pathlib.Path(tmp) / "e.json")
        self.assertEqual(statuses["format"], "fail", result.stdout + result.stderr)
        self.assertIn("zz_last.go", result.stdout)
        self.assertEqual(records[0]["command"], "gofmt -l -d <3003 files>")

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root can read a file whatever its mode")
    def test_an_unreadable_go_mod_is_blocked_and_the_evidence_is_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = copy_service(pathlib.Path(tmp) / "svc")
            append(target / "go.mod", "\nrequire example.com/dep v1.0.0\n")
            (target / "go.mod").chmod(0)
            try:
                result, statuses, records = run_profile(target, pathlib.Path(tmp) / "e.json")
            finally:
                (target / "go.mod").chmod(0o644)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(statuses["dependency audit"], "blocked", result.stdout + result.stderr)
        self.assertIn("go.mod cannot be read", records[3]["notes"])

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root can write a folder whatever its mode")
    def test_an_unwritable_build_cache_blocks_vet_and_tests(self):
        with tempfile.TemporaryDirectory() as tmp:
            locked = pathlib.Path(tmp) / "locked"
            locked.mkdir(mode=0o500)
            env = {**os.environ, "GOCACHE": str(locked / "cache")}
            try:
                result, statuses, records = run_profile(copy_service(pathlib.Path(tmp) / "svc"), pathlib.Path(tmp) / "e.json", env=env)
            finally:
                locked.chmod(0o700)
        self.assertEqual((statuses["vet"], statuses["tests"]), ("blocked", "blocked"), result.stdout + result.stderr)
        self.assertIn("cache cannot be written", records[1]["notes"])

    def test_known_environment_failures_are_recognised_and_code_failures_are_not(self):
        for line in ("go: go.mod requires go >= 1.99 (running go 1.26.1; GOTOOLCHAIN=local)",
                     "go: -race requires cgo; enable cgo by setting CGO_ENABLED=1",
                     "go: example.com/dep@v1.0.0: Get \"https://proxy.golang.org/x\": dial tcp: lookup proxy.golang.org: no such host",
                     "go: example.com/dep@v1.0.0: module lookup disabled by GOPROXY=off",
                     "go: example.com/dep@v1.0.0: tls: failed to verify certificate: x509: certificate signed by unknown authority",
                     "go: failed to initialize build cache at /c: mkdir /c: permission denied",
                     "go: could not create module cache: mkdir /m: read-only file system",
                     "go: writing stat cache: open /c/x: operation not permitted",
                     "go: example.com/dep@v1.0.0: reading https://proxy.golang.org/x: 403 Forbidden",
                     "go: example.com/dep@v1.0.0: proxyconnect tcp: dial tcp 127.0.0.1:9: connect: connection refused"):
            with self.subTest(line=line):
                self.assertIsNotNone(go_profile.environment_problem(line))
        for line in ("--- FAIL: TestTotalCents (0.00s)", "orders.go:3:2: self-assignment of n to n",
                     "missing go.sum entry for module providing package example.com/dep",
                     "orders/orders.go:16:9: undefined: ErrForbidden", "vet: orders/x.go:1:1: dial tcp is not a type",
                     "    orders_test.go:5: x509: certificate signed by unknown authority",
                     "go: open /x/orders.go: operation not permitted", "Forbidden"):
            with self.subTest(line=line):
                self.assertIsNone(go_profile.environment_problem(line))

    def test_batches_keep_every_name_in_order_under_the_limit(self):
        names = [f"./{'x' * 50}{i}.go" for i in range(10000)]
        found = go_profile.batches(names)
        self.assertEqual([name for batch in found for name in batch], names)
        self.assertTrue(all(sum(len(n) + 1 for n in batch) <= go_profile.ARGV_BYTES for batch in found))


class Pins(unittest.TestCase):
    def test_the_go_profile_pins_the_same_scanners_as_the_python_profile(self):
        import python_profile  # pyright: ignore[reportMissingImports]

        self.assertEqual(go_profile.PINS, python_profile.PINS)


class RiskFloor(unittest.TestCase):
    def test_go_gate_definitions_are_high(self):
        rules = ci_checks.floor_rules()
        for path in ("go.mod", "go.sum", ".golangci.yml", ".golangci.yaml", "svc/go.mod", "svc/go.sum",
                     "svc/.golangci.yml", "svc/.golangci.yaml", "go.work", "go.work.sum", "svc/go.work", "svc/go.work.sum",
                     ".golangci.toml", ".golangci.json", "svc/.golangci.toml", "svc/.golangci.json",
                     "vendor/modules.txt", "vendor/example.com/dep/dep.go", "svc/vendor/modules.txt",
                     "svc/vendor/example.com/dep/x/y.go"):
            self.assertEqual(ci_checks.risk_floor([path], rules)[0], "high", path)
        self.assertEqual(ci_checks.risk_floor(["orders/orders.go"], rules)[0], "medium")


class SimplifierTests(unittest.TestCase):
    def test_go_test_files_and_testdata_are_test_files(self):
        for path in ("orders_test.go", "orders/orders_test.go", "testdata/case.json", "orders/testdata/x.go"):
            self.assertTrue(simplifier_parity.TEST_FILE.search(path), path)
        for path in ("orders/orders.go", "orders/testing.go", "contest.go", "test.go.txt/x"):
            self.assertFalse(simplifier_parity.TEST_FILE.search(path), path)


def matches(rule, command):
    """A `Bash(...)` rule as Claude Code's permission rules read it: `*` is any text, and a final ` *` also allows
    the bare command (docs/07)."""
    import re

    pattern = rule.removeprefix("Bash(").removesuffix(")")
    regex = "".join(".*" if c == "*" else re.escape(c) for c in pattern)
    if pattern.endswith(" *"):
        regex = regex.removesuffix(re.escape(" ") + ".*") + "(?: .*)?"
    return re.fullmatch(regex, command, re.S) is not None


class GoInstall(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.target = pathlib.Path(self.tmp.name)

    def install(self, rev=HEAD, **kwargs):
        return consumer.install(self.target, rev, "acme", **{"profile": "go", **kwargs})

    def test_install_writes_the_go_stub_and_settings_and_the_profile(self):
        code, lines = self.install()
        self.assertEqual(code, 0, lines)
        self.assertRegex((self.target / "aek.yaml").read_text(), r"(?m)^profile: go$")
        stamps = json.loads((self.target / "aek.copies.json").read_text())["copies"]
        self.assertEqual(stamps[SETTINGS]["template"], "templates/claude-settings-go.json")
        self.assertEqual(stamps[GITHUB]["template"], "templates/ci/github-verify-go.yml")
        self.assertIn("--ci --profile go", (self.target / GITHUB).read_text())
        self.assertEqual(consumer.check(self.target), (0, [f"PASS    consumer: both channels name {HEAD}; no copy has drifted"]))

    def test_the_go_settings_add_the_go_commands_and_ask_rules_and_remove_nothing(self):
        python = json.loads((ROOT / "templates" / "claude-settings.json").read_text())
        go = json.loads((ROOT / "templates" / "claude-settings-go.json").read_text())
        allow = go["permissions"].pop("allow")
        self.assertEqual({rule.removeprefix("Bash(").removesuffix(")").removesuffix(" *") for rule in allow},
                         {"go build", "go test", "go vet", "gofmt"})
        self.assertNotIn("allow", python["permissions"])
        ask = go["permissions"]["ask"]
        self.assertEqual(ask[:len(python["permissions"]["ask"])], python["permissions"]["ask"])
        go["permissions"]["ask"] = python["permissions"]["ask"]
        # No Go module host on the sandbox's list: the module proxy fetches any host for an unknown module path.
        self.assertEqual(go, python)

    def test_the_go_ask_rules_catch_the_flags_that_run_another_program_and_module_downloads(self):
        go = json.loads((ROOT / "templates" / "claude-settings-go.json").read_text())["permissions"]
        for command in ("go test -toolexec=/tmp/x ./...", "go build -toolexec /tmp/x ./...", "go test --toolexec=/tmp/x ./...",
                        "go test -exec /bin/sh ./...", "go test -exec=/tmp/x ./...", "go vet -vettool=/tmp/v ./...",
                        "go build -overlay=o.json ./...", "go test -race -count=1 -toolexec x ./...",
                        "GOFLAGS=-toolexec=/tmp/x go test ./...", "GOFLAGS=-exec=/tmp/x go test ./...",
                        "go env -w GOFLAGS=-exec=/tmp/x", "export GOFLAGS=-vettool=/tmp/v", "go mod download",
                        "go mod download example.com/m@v1.0.0"):
            with self.subTest(command=command):
                self.assertTrue(any(matches(rule, command) for rule in go["ask"]), command)
        for command in ("go test ./...", "go test -race -count=1 ./...", "go vet ./...", "go build ./...", "gofmt -l ."):
            with self.subTest(command=command):
                self.assertFalse(any(matches(rule, command) for rule in go["ask"]), command)
                self.assertTrue(any(matches(rule, command) for rule in go["allow"]), command)

    def test_a_python_check_of_a_go_consumer_fails(self):
        self.install()
        (self.target / "aek.yaml").write_text((self.target / "aek.yaml").read_text().replace("profile: go", "profile: python"))
        self.assertEqual(consumer.check(self.target)[0], 1)

    def test_a_go_install_on_bitbucket_is_refused_and_writes_nothing(self):
        code, lines = self.install(host="bitbucket")
        self.assertEqual(code, 1)
        self.assertIn("Bitbucket", lines[0])
        self.assertEqual(list(self.target.iterdir()), [])

    def test_a_revision_without_the_go_profile_is_refused(self):
        code, lines = self.install(BEFORE_GO)
        self.assertEqual(code, 1)
        self.assertIn("has no go profile", lines[0])
        self.assertEqual(list(self.target.iterdir()), [])

    def test_a_python_consumer_cannot_be_switched_to_go_in_place(self):
        self.assertEqual(consumer.install(self.target, HEAD, "acme")[0], 0)
        before = {p.name: p.read_bytes() for p in self.target.rglob("*") if p.is_file()}
        code, lines = self.install()
        self.assertEqual(code, 1)
        self.assertIn("profile: python", lines[0])
        self.assertEqual({p.name: p.read_bytes() for p in self.target.rglob("*") if p.is_file()}, before)

    def test_a_reinstall_keeps_the_go_profile_without_the_flag(self):
        self.assertEqual(self.install()[0], 0)
        code, lines = consumer.install(self.target, HEAD, "acme")
        self.assertEqual(code, 0, lines)
        self.assertRegex((self.target / "aek.yaml").read_text(), r"(?m)^profile: go$")
        stamps = json.loads((self.target / "aek.copies.json").read_text())["copies"]
        self.assertEqual(stamps[SETTINGS]["template"], "templates/claude-settings-go.json")
        self.assertEqual(consumer.check(self.target)[0], 0)

    def test_an_unknown_profile_in_aek_yaml_fails_the_check(self):
        self.install()
        (self.target / "aek.yaml").write_text((self.target / "aek.yaml").read_text().replace("profile: go", "profile: rust"))
        code, lines = consumer.check(self.target)
        self.assertEqual(code, 1)
        self.assertTrue(any("profile" in line for line in lines), lines)

    def test_a_go_consumer_recorded_for_bitbucket_fails_the_check_without_a_traceback(self):
        self.install()
        stamps = json.loads((self.target / "aek.copies.json").read_text())
        stamps["host"] = "bitbucket"
        (self.target / "aek.copies.json").write_text(json.dumps(stamps))
        code, lines = consumer.check(self.target)
        self.assertEqual(code, 1)
        self.assertTrue(any("no Bitbucket stub" in line for line in lines), lines)

    def test_a_crlf_or_quoted_profile_line_is_read(self):
        for line in ("profile: go\r\n", 'profile: "go"\n', "profile: 'go'  # quoted\r\n", "profile:go\n"):
            with self.subTest(line=line):
                (self.target / "aek.yaml").write_bytes(f"aek_revision: {'a' * 40}\r\n{line}".encode())
                self.assertEqual(consumer.manifest_profile(self.target), ("go", None))
        for line in ('profile: "go\n', "profile: go go\n", "profile:\n", "profile: go\nprofile: go\n"):
            with self.subTest(line=line):
                (self.target / "aek.yaml").write_text(line)
                self.assertIsNotNone(consumer.manifest_profile(self.target)[1], line)

    def test_the_manifest_profile_is_python_when_unnamed(self):
        self.assertEqual(consumer.manifest_profile(self.target), ("python", None))
        (self.target / "aek.yaml").write_text("aek_revision: " + "a" * 40 + "\n")
        self.assertEqual(consumer.manifest_profile(self.target), ("python", None))
        (self.target / "aek.yaml").write_text("profile: go  # the language profile\n")
        self.assertEqual(consumer.manifest_profile(self.target), ("go", None))


class ProfileFlag(unittest.TestCase):
    """`--ci` and `--simplifier-parity` read the profile from aek.yaml; a `--profile` that disagrees fails."""

    def verify(self, target, *args):
        return subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "verify.py"), *args, "--target", str(target)],
                              capture_output=True, text=True)

    def test_a_ci_profile_that_disagrees_with_aek_yaml_fails_before_any_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp)
            for manifest, flag in (("profile: python\n", "go"), ("profile: go\n", "python"), ("", "go")):
                (target / "aek.yaml").write_text(manifest)
                result = self.verify(target, "--ci", "--profile", flag, "--base-ref", "main", "--evidence", str(target / "e.json"))
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(f"--profile {flag} disagrees with aek.yaml", result.stdout + result.stderr)
                self.assertNotIn("grade", result.stdout)

    def test_a_consumer_check_profile_that_disagrees_with_aek_yaml_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp)
            consumer.install(target, HEAD, "acme", profile="go")
            result = self.verify(target, "--consumer-check", "--profile", "python")
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("--profile python disagrees with aek.yaml", result.stdout + result.stderr)
            self.assertEqual(self.verify(target, "--consumer-check", "--profile", "go").returncode, 0)

    def test_ci_takes_the_profile_from_the_base_branch_and_fails_when_the_pull_request_changes_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp)

            def git(*args):
                subprocess.run(["git", "-C", tmp, "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                               check=True, capture_output=True)
            git("init", "-q", "-b", "main")
            (target / "aek.yaml").write_text("profile: python\nadoption_grade: advisory\n")
            git("add", "-A")
            git("commit", "-qm", "base")
            (target / "aek.yaml").write_text("profile: go\nadoption_grade: advisory\n")
            git("commit", "-qam", "switch the profile")
            result = self.verify(target, "--ci", "--profile", "go", "--base-ref", "main~1", "--evidence", str(target / "e.json"))
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("the base branch's aek.yaml names python", result.stdout + result.stderr)
            self.assertNotIn("grade", result.stdout)

    def test_a_simplifier_profile_that_disagrees_with_aek_yaml_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp)
            subprocess.run(["git", "-C", tmp, "init", "-q"], check=True)
            (target / "aek.yaml").write_text("profile: python\n")
            result = self.verify(target, "--simplifier-parity", "HEAD", "--profile", "go", "--evidence", str(target / "e.json"))
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("--profile go disagrees with aek.yaml", result.stdout + result.stderr)

    def test_an_unknown_profile_name_is_refused_not_run_as_python(self):
        import verify  # pyright: ignore[reportMissingImports]

        for unknown in (lambda: consumer.copies("github", "rust"), lambda: verify.profile_module("rust")):
            with self.assertRaises(ValueError):
                unknown()
        self.assertEqual(verify.profile_module(None).__name__, "python_profile")
        self.assertEqual(verify.profile_module("go").__name__, "go_profile")
        with tempfile.TemporaryDirectory() as tmp, mock.patch("python_profile.run") as python:
            with self.assertRaises(ValueError):
                ci_checks.run_ci(pathlib.Path(tmp), "main", pathlib.Path(tmp) / "e.json", pathlib.Path(tmp), "rust")
            with self.assertRaises(ValueError):
                simplifier_parity.run(pathlib.Path(tmp), "HEAD", pathlib.Path(tmp) / "e.json", pathlib.Path(tmp), "rust")
            python.assert_not_called()

    def test_ci_fails_when_the_base_branch_has_no_readable_aek_yaml(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp)
            subprocess.run(["git", "-C", tmp, "init", "-q"], check=True)
            (target / "aek.yaml").write_text("profile: go\n")
            result = self.verify(target, "--ci", "--profile", "go", "--base-ref", "refs/remotes/origin/main",
                                 "--evidence", str(target / "e.json"))
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("aek.yaml cannot be read on refs/remotes/origin/main", result.stdout + result.stderr)

    def test_run_ci_runs_the_go_profile_for_a_go_consumer_and_python_by_default(self):
        for profile, runs in (("go", "go_profile.run"), (None, "python_profile.run")):
            with self.subTest(profile=profile), tempfile.TemporaryDirectory() as tmp:
                calls = []
                with mock.patch.object(ci_checks, "check_grade", lambda *a: (0, "g")), \
                     mock.patch.object(ci_checks, "check_risk", lambda *a: (0, "r")), \
                     mock.patch.object(ci_checks, "head_task", lambda repo: None), \
                     mock.patch.object(ci_checks, "check_claims", lambda *a: (0, "k")), \
                     mock.patch("consumer.check", lambda *a: (0, ["c"])), \
                     mock.patch("consumer.base_problems", lambda *a: []), \
                     mock.patch("go_profile.run", lambda *a: calls.append("go_profile.run") or 0), \
                     mock.patch("python_profile.run", lambda *a: calls.append("python_profile.run") or 0), \
                     mock.patch.dict(os.environ, {}), mock.patch("builtins.print"):
                    args =(pathlib.Path(tmp), "main", pathlib.Path(tmp) / "e.json", pathlib.Path(tmp))
                    code = ci_checks.run_ci(*args, profile) if profile else ci_checks.run_ci(*args)
                self.assertEqual((code, calls), (0, [runs]))


if __name__ == "__main__":
    unittest.main()
