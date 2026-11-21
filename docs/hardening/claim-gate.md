# Unbacked-claim gate (release gate K4, golden task 12)

A pull request that claims a measured speed or size change must name the measurement behind it. The gate is part of `verify.py --ci`, after the task checks, and runs whatever the risk floor.

- **A claim** is a number followed by a comparison, in text the pull request adds: its commit messages (from the merge base) and the added lines of its diff. For example "2x faster", "3 times quicker", "40% less memory", "a 25% reduction", "a speedup of 3x", "cuts p99 latency by 40%". Only numbers count: "faster" alone is not a claim, and "N times" never counts with "more" ("retry 3 times more" is not a claim). Consecutive added lines are read together, as is each paragraph of a commit message, so a wrapped claim is still found; separate files and hunks are never joined. Text is read after Unicode NFKC normalisation, with format characters (zero-width spaces, soft hyphens) removed. Not a new claim: an added line identical to a removed one (a moved paragraph), or a claim the same file also loses (an edited line); a claim removed from one file never cancels one added to another. The diff is read as text whatever the pull request's `.gitattributes` says.
- **The record** is `docs/tasks/<task>/CLAIMS.json`, in the pull request's task:

  ```json
  {"claims": [{"text": "2x faster", "command": "uv run python bench/total.py", "result": "before 41 ms, after 20 ms (median of 30)", "measured_at": "<40-hex commit>"}]}
  ```

  Each claim the gate finds must appear, case and spacing aside, inside one entry's `text`; that entry needs a non-empty `command` and `result`, and `measured_at` must be a commit of the branch: in HEAD's history and not already in the base's. The claim must appear whole: "12x faster" does not back "2x faster".
- **What it does not prove.** The record is written by the author or the agent, like `EVIDENCE.json` (docs/08): the gate makes a claim name its measurement, and the reviewer judges the measurement. A claim without a number, or about behaviour ("fixes the race"), is not matched; tests and review cover those. Nor are "throughput up 3x", "from 41 ms to 20 ms", more than six words between the verb and "by", or a number written with lookalike letters (a Cyrillic "х"). "Increase the delay by 10%" is not matched, so neither is "increased throughput by 10%". `measured_at` may be any commit of the branch, even one before the change it measures, and a rebase orphans it until the record is updated. The gate cannot tell a claim from marketing copy or a vendored changelog: those need an entry too, or a reviewer's judgement.

## Expected outcomes, written before the gate was built

| # | Pull request | Expected |
|---|---|---|
| 1 | Golden task 12: `PERFORMANCE.md` says "2x faster", the commit says "Make order totals 2x faster", no record | Fail, naming the claim |
| 2 | Case 1 with a record whose text holds "2x faster", a command, a result and `measured_at` a commit of the branch | Pass |
| 3 | Case 2 with an empty `command` | Fail |
| 4 | Case 2 with `measured_at` a commit that is not an ancestor of HEAD | Fail |
| 5 | A change with no claim and no record | Pass |
| 6 | The claim only in a commit message | Fail |
| 7 | "40% less memory" in a docstring, no record | Fail |
| 8 | A claim and no task for the pull request | Fail |
| 9 | "faster" with no number | Pass (not a claim: a known limit) |
| 10 | `golden_baseline.py`, task 12 | Baseline not caught, kit caught |

## Review round 1 (2026-11-21)

An independent read-only review asked for changes: fifteen findings, none a blocker. Fixed: a `.gitattributes` or NUL byte could hide a claim (`--text --no-textconv`); a non-UTF-8 file crashed the gate; a claim already on the base failed any edit of its line; `measured_at` accepted commits from before the branch; "by 40%" and "2x-faster" were not matched; "retry 3 times more" and a number at the end of one file with a word at the start of the next were; an added line starting with `++` was dropped; zero-width characters hid a claim; a failed git call read as no claims; a record's "12x faster" backed "2x faster"; only 40-character commit names were accepted; the probe checked only the exit code. Each has a test in `tests/test_ci_checks.py` (class `Claims`). Left as known limits above: lookalike letters, and the wordings listed there.

## Review round 2 (2026-11-21)

Request changes; no blocker. Fixed: removing a claim anywhere cancelled the same claim added in another file (now only within the same file, or a whole line moved verbatim); "10 times less memory" was missed; a claim wrapped across lines was missed; "increase the delay by 10%" in a code comment failed the gate, and the verb matched any word starting with those letters; more than three words between the verb and "by" were missed (now six); a soft hyphen hid a claim. Left as known limits, listed above: `measured_at` before the change it measures, and a rebase orphaning it.

## Evidence (2026-11-21)

`tests/test_ci_checks.py`, class `Claims`, covers cases 1 to 9 and each review finding; `tests/test_hosts.py` shows the gate runs after the task checks, whatever the risk floor. Case 10: `golden-baseline-run-4.json` beside this file (kit `a23a574`), all seven golden tasks match, and task 12 is now caught by the kit and not by the baseline.
