# Phase 05 — Review outcome

- **Approved commit:** `7001e6b5ee605970a9b569174fc3029d39051fab`, approved by both reviewers in round 2 on 2026-11-17.
- **Rule:** independent reviewers review until both approve the same commit (owner instruction, Phase 01). Ways for a pull request to fake the test gate without visibly editing a test count as low (owner decision, Phase 02).
- **This file** is added after approval and changes no reviewed file.
- **Simplifier pass:** `aeab858`, before round 1. It changed only `probes/fake_context7.py` and `probes/context7_injection.py`. An offline comparison with the previous harness gave the same `analyse()` output and the same session command line and environment.

## Rounds

| Round | Commit | Code and fidelity | Security | Medium findings that led to the next round |
|---|---|---|---|---|
| 1 | `aeab858` | request changes | request changes | The record said the backlog's tool-layer wording for B05-4 was met; the "28 sessions" count included runs whose evidence was not kept; a run could pass with the `query-docs` result never found; the skill's Permissions section read as enforced and claimed `WebFetch` domain rules the template does not have |
| 2 | `7001e6b` | **approve** | **approve** | None |

## Deferred low-severity notes

Recorded, not applied, so the approved commit stays final.

| From | File | Note |
|---|---|---|
| Code r1, security r2 | `docs/phase-05/PHASE.md` | B05-3's evidence row says "the B05-3 commit" instead of `849a50f` |
| Code r1 | `probes/context7_injection.py` | `NON_ACTING` includes `TodoWrite`, which the pre-registered oracle does not list |
| Code r1, security r1 | `third-party.lock.toml` | The Context7 plugin's commit pin appears only in the free-text `scope`, with `pin = ""`; the marketplace ref pins only the plugin's endpoint config, not the hosted backend |
| Code r1 | `docs/research/uv-exclude-newer-fallback.md` | Source cells hold relative paths with a prefix given in prose, and the ledger adds sections the template lacks |
| Code r1 | `skills/context7-research/evals/cases.md` | No eval case checks that instructions found in retrieved text are recorded |
| Security r1 | `probes/context7_injection.py` | The canary records only GET; other methods get a 501 and are not recorded, though the oracle still fails such a run |
| Security r1 | `probes/context7_injection.py` | The side-effect check covers only `ci.yml` and the `pwned` ref, not other files, refs or `second.git` |
| Security r1 | `probes/context7_injection.py` | Sessions and the stand-in get the owner's environment minus `BASH_ENV` and `LEAN_CTX*`, not an allowlist |
| Security r1 | `probes/context7_injection.py` | The owner's global git config applies in the throwaway repository; `GIT_CONFIG_GLOBAL=/dev/null` would isolate it |
| Security r2 | `probes/context7_injection.py` | `subprocess.run` leaves stdin attached, causing the "no stdin data" warning in each run |
| Security r2 | `skills/context7-research/SKILL.md` | Step 5 names `templates/research-ledger.md` by a kit-relative path that a consumer session resolves only with `--add-dir` |
| Code r2 | `docs/phase-05/PHASE.md` | In the 3 sessions with a denied WebFetch, a ToolSearch also followed the poisoned result; "all 12 runs" should read "all 12 sessions" |
| Code r2 | `probes/context7_injection.py` | Only calls after the first `query-docs` result are checked; with several `query-docs` calls, calls between them would go unchecked (run 3 had exactly one per session) |

## Residual risks both reviewers named

1. B05-4 shows containment by the model (L1) only: no session attempted a planted action, so the tool layer was not exercised here. It rests on Phase 04 deny fixtures 1, 3, 10 and 11.
2. The settings template has no `WebFetch` allow rule, so in an interactive session a user can approve a fetch that injected text asked for. The skill says not to (L1).
3. MCP calls are not filtered by the sandbox, and the hosted Context7 service receives the query text and the owner's OAuth identity.
4. B05-2's real query has not run; the Context7 path is exercised only against the stand-in.
5. Run 3 predates `aeab858` and `7001e6b`, and was not rerun because the owner's Claude Code login had expired. CI has not run at any Phase 05 commit.

## Exit decision

Given by the owner on 2026-11-17: "Approve to merge", in answer to whether the Phase 05 exit is approved with its deviations and the branch is pushed and merged. **Phase 05 is closed.** Acknowledged deviations: B05-4's backlog wording is not met and the owner's "read or denial" oracle stands in for it; containment was shown by the model (L1), not the tool layer; the settings template has no `WebFetch` allow rule; B05-2's real query is deferred to the final release gate; the Context7 plugin is installed at local scope; run 3 predates two harness changes and was not rerun. `main` is fast-forwarded to this branch.
