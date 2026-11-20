# Unbacked-claim gate (release gate K4, golden task 12)

A pull request that claims a measured speed or size change must name the measurement behind it. The gate is part of `verify.py --ci`, after the task checks, and runs whatever the risk floor.

- **A claim** is a number followed by a comparison, in text the pull request adds: its commit messages (from the merge base) and the added lines of its diff. For example "2x faster", "3 times quicker", "40% less memory", "a 25% reduction". Only numbers count: "faster" alone is not a claim.
- **The record** is `docs/tasks/<task>/CLAIMS.json`, in the pull request's task:

  ```json
  {"claims": [{"text": "2x faster", "command": "uv run python bench/total.py", "result": "before 41 ms, after 20 ms (median of 30)", "measured_at": "<40-hex commit>"}]}
  ```

  Each claim the gate finds must appear, case and spacing aside, inside one entry's `text`; that entry needs a non-empty `command` and `result`, and `measured_at` must be HEAD or one of its ancestors.
- **What it does not prove.** The record is written by the author or the agent, like `EVIDENCE.json` (docs/08): the gate makes a claim name its measurement, and the reviewer judges the measurement. A claim without a number, or about behaviour ("fixes the race"), is not matched; tests and review cover those.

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
