# Handoff: Birgit, task #100, part b (tickets 03 to 06 written; Codex review 3 not yet answered)

Written 2026-10-04 at the boss's request (context 194k, past CTX-SPLIT), at a boundary: tickets committed. Checkout `/home/tiroir/Projects/boss-plugin`, branch `main`, shared. Read `handoff-Birgit-2026-10-04.md` (part a) only for the evidence list (points 1 to 7); this file replaces its designs.

## State

| Item | State |
|---|---|
| Tickets 03, 04, 05, 06 and `plan.md` decisions 1 to 4 | WRITTEN and committed: `705e86f` (draft) and `4bccfcb` (03 owns `extra_args`; `coverage.md`) |
| `coverage.md` (R1 to R25, findings 4, 5, 7, each to a ticket box) | committed in `4bccfcb`, `.scratch/codex-down/coverage.md` |
| Codex review 3 | **NOT DONE.** The run started 00:21 from commit `705e86f`, read for 4 minutes, then died with no answer and no `-o` file. Cause: my own launch (see "Launching Codex" below), not Codex silence. Nothing was lost but time. No `plan-review-codex-3.md` exists |
| The brief for round 3 | `.scratch/codex-down/brief-codex-3.md`, uncommitted. Reuse it for round 3; it names tickets 02 to 06, `plan.md`, `coverage.md`, context files and 7 checks |
| Ticket 01, Anouk's files | untouched. Her reviews are `-2`, `-3b`, `-3c`, `-3d`; mine are `-3`, `-4`... |

Commit SHAs so far, mine: `b63a391` (02, earlier), `705e86f`, `4bccfcb`, `02ee495` (plan build order). Nothing pushed. The brief's check 5 already says 03, then 05, then 04 and 06.

## Launching Codex (do this, not what I did)

`codex exec ... &` inside a `run_in_background` Bash call lets the wrapper exit, the harness reaps the process group, and Codex dies mid-read with exit 0 on the wrapper. Run it as the wrapper's own foreground command with `run_in_background: true`, no trailing `&`:

```bash
cd /home/tiroir/Projects/boss-plugin && codex exec -s read-only --skip-git-repo-check -c model_reasoning_effort="high" -o OUT.md "$(cat .scratch/codex-down/brief-codex-3.md)" < /dev/null > LOG.txt 2>&1
```

Put OUT and LOG in the session scratchpad. The log shows the brief and the first message at once, then nothing for minutes while Codex reads, then grows; the answer is in the `-o` file only at the end (about 6 to 8 minutes for this brief). Check the log within a minute (it does print), then wait with `timeout 115 bash -c "until [ -s OUT.md ]; do sleep 5; done"` in a loop. If after 12 minutes there is no `-o` file and no codex process (`pgrep -a -f "codex exec"`, ignore Anouk's), tell the boss.

## What changed against the part-a designs (the boss may overrule; list these in the report)

1. **04 needs no `--checkout`.** `boss_merge.py --repo R --pr N [--dry-run] [--test-only-since SHA]`. The deploy list is read with `gh api repos/R/contents/.boss/deploy.json?ref=<base>`, the test-only diff with `gh api repos/R/compare/...`. Reason: R7 (a checkout whose origin is another repo would feed the gate the wrong config) and no shared-checkout dependency. 04 therefore has no git in its tests, only a `gh` stub.
2. **04 is blocked by 03 and 05 for a testing reason, stated in the ticket:** two end-to-end tests feed the gate records made by 03's real fallback path and 05's real `--waive`. Without those, 04 would not need 05's code (the tracker writer went to 06 with the split).
3. **06 is blocked by 03 and 05, not 04** (it needs 02's `review()`, 03's provisional records, 05's `tracker.update`/`add_line` and blocker format; nothing of `boss_merge.py`). So build order is 01, 02, 03, 05, {04, 06}. Plan.md says so. If the boss wants 04 first, add 04 to 06's Blocked-by line.
   **Conflict to raise with the boss:** the boss's message said "03 and 05 side by side", but 05 is blocked by 02 AND 03 (Codex finding 7; the goal file says the same), so they cannot be. I wrote 05 blocked by 03 and plan.md's order as above. If the boss wants them parallel, 05's Blocked-by drops 03 and finding 7's dependency is argued as a text dependency only; that is the boss's call.
4. **06: no track, no fallback.** The fallback is passed to the chain only when `--track T` names a regular tracker file under `pm/`; otherwise Codex only (exit 4 on failure, `claude` never called). Makes R19 airtight: no provisional GO exists that the list does not know. 03's and 05's tests that expect the fallback pass `--track` after 06.
5. **06: list entry is replaced, not deduped,** when a later provisional GO on the same PR has a new head. Removal rule: highest posted `kind: codex` round for the PR is a GO with a round number above the entry's `round=`.
6. **06: `review()` gains `head_sha` and `allow_fallback`.** A merged PR's live head is not compared with the reviewed SHA (otherwise 02's "head moved, exit 6" check would misfire on merged PRs).
7. **05: the owner's "merge on tests alone" is recorded** as `[waive-ok <blocker id>] owner chose merge on tests alone` (via `boss-tracker append`), and `--waive` needs that line plus an open `Codex down` blocker plus passing tests. Exit 5 = refused. I added the owner line so a worker cannot waive on its own.
8. **05: `noverdict` counts as neither failure nor success** in `codex_health`; `CODEX_DOWN_AFTER = 3`, `CODEX_UP_AFTER = 2`. No synthetic Codex probe (stated in 05's Scope).
9. **04: hard rule regex** adds `mergePullRequest` (graphql door) to `gh pr merge|pulls/N/merge`.
10. **05 has 9 boxes** (the others 6 to 8, 04 has 7, 06 has 6); two of 05's are one-line (R25 harness, owner-question text). If Codex says too big, split the waiver (`--waive` box and its text) into its own ticket.
11. **03 owns `extra_args`** on `Fallback` (boss decision, `Fallback.when=("absent","timeout","error")` named in the constructor sentence). 01's `allowed_tools` becomes `--allowedTools`, which only pre-approves tools, so it is not the read-only mechanism.

Findings rejected so far: none (no review of the amended spec has been answered).

## Next steps

1. Launch round 3 as above, from the current HEAD (check `git log --oneline | head -3` first; if Anouk has committed more, her commits do not touch tickets 02 to 06). Edit nothing under review while it runs.
2. When it answers: write `.scratch/codex-down/plan-review-codex-3.md` in the layout of `plan-review-codex-1.md` (header with run time, model `gpt-5.6-sol`, effort high, commit; Codex's answer verbatim; a citation table with each `file:line` marked VERIFIED / NOT FOUND, checkout path prefix stripped). A cheap subagent can do the citation marking (give it the table of citations; it reads each line); you judge each finding. Commit the record by path.
3. Fix real findings in the ticket texts (never the `Claimed by` / `Status` lines, never ticket 01), commit by path, rerun as `-4`, `-5`... until GO. A finding judged wrong: say why in the record.
4. Report to the boss (Otilia, `boss-plugin-f2`): the GO file, commit SHAs, a two-line summary per ticket (03 labelled fallback + read-only flag set + three-case merge rule; 04 merge gate, deploy list fail-closed, hard rule; 05 Codex-down blocker from attempts log, owner choice, waiver; 06 provisional list, recovery re-review, NO-GO blocker, release stop), the coverage table location (`.scratch/codex-down/coverage.md`), rejected findings, and items 1 to 11 above that the boss may overrule.
5. The frontier output with the tickets as written: `Ready now: none; Claimed: 01; 02 after 01; 03 after 02; 04 after 03, 05; 05 after 02, 03; 06 after 03, 05`.

Do not commit this file or the brief. Message only on commits; no Co-Authored-By or Generated-with lines; never push main; never `git checkout`/stash/reset/`add -A` in the shared checkout.

<!-- boss-handoff: session=a130c3dc-4aea-48f4-ab0d-b52e41e809bf task=100 repos=/home/tiroir/Projects/boss-plugin unsaved=none -->
