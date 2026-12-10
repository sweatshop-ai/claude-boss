# Handoff: Birgit, task #100, part c (Codex round 3 answered NO-GO; fixes designed, NOT yet written)

Written 2026-10-04 ~01:00 at the boss's 150k rule, at a boundary: round 3 is written and committed. Checkout `/home/tiroir/Projects/boss-plugin`, branch `main`, shared, nothing deploys. Read this file only; the dispositions are in `.scratch/codex-down/plan-review-codex-3.md` (committed `8639f22`: Codex's answer verbatim, 49 citations VERIFIED, a one-line disposition per finding). Re-read that table, then write the tickets from the contract below. Do not re-derive the analysis.

## State

| Item | State |
|---|---|
| Round 3 | DONE. NO-GO, 23 findings (1-22 on tickets and coverage table, 23 on size). Record `plan-review-codex-3.md`, commit `8639f22`. Codex answered in about 8 min with `run_in_background: true`, foreground command, no `&` |
| Tickets 02 to 06, plan.md, coverage.md | UNCHANGED since `02ee495`. The fixes below are decided and not yet written |
| Ticket 01 | untouched, Anouk's. No finding touches it |
| Dispositions | 19 real and fixed in the design, 12 and 17 partly, 18 to 21 right and accepted as residual risks (coverage.md says so). None rejected. Section "Disposition" of the record says what each fix is |
| Fix commit | none yet. When it lands, append its SHA to the end of `plan-review-codex-3.md` ("Fix commit: ...") and commit that by path |

## The structural decision (finding 23): 11 tickets, not 6

Codex counted 14 / 12 / 9 boxes in 02 / 03 / 05 and called 04 and 06 too dense. Per the brief's own check 6 that is real, so the tickets split. Numbers 02 to 06 stay; 07 to 11 are new. `frontier.py` reads `NN-slug.md`, `**Blocked by:**`, `**Status:**` (no `Claimed by` on any of these; never write one).

| Ticket | File (new ones) | Holds | Blocked by |
|---|---|---|---|
| 02 | (exists) | the command, record, rounds, attempts, failures | 01 |
| 07 | `07-review-brief-and-comment.md` | fence/injection, findings lines, redaction, skill text naming `boss_review.py` | 02 |
| 03 | (exists) | fallback confinement: flags, `extra_args`, argv test, `--check-fallback`, timeouts | 02 |
| 08 | `08-fallback-review.md` | when the fallback runs, label, `kind: provisional`, comment, both-down, SKILL.md merge rule | 03, 07 |
| 05 | (exists) | `CODEX_DOWN_AFTER/UP_AFTER`, `codex_health.py`, `tracker.update`/`add_line`, `review(track=)`, raise and clear the blocker | 02, 08 |
| 09 | `09-owner-choice-and-waiver.md` | `[codex-choice <id>]` record, `codex_health.py --choice`, `AskUserQuestion` skill text, `--waive`, final-wording text test | 05, 08 |
| 06 | (exists) | the provisional list: entry write, read-back, no-track-no-fallback, removal rule | 05, 08 |
| 10 | `10-recheck-and-release-stop.md` | `review()` params `head_sha`/`allow_fallback`, `boss_recheck.py`, post-merge NO-GO blocker, SKILL trigger and release stop | 06 |
| 04 | (exists) | `boss_merge.py` gate: command, decision table, deploy list, tests | 08, 09 |
| 11 | `11-gate-enforcement.md` | `--test-only-since`, the `boss-run` hard rule, SKILL.md merge-order text and its stated limits | 04 |

Build order: 01, 02, {07, 03}, 08, 05, {09, 06}, {04, 10}, 11. Tell the boss: 05 is now blocked by 02 and 08 (08 holds the fallback the owner option "accept the fallback review" needs; 03 is behind it), the boss's answer (a) still holds in spirit. Each ticket: aim at 5 to 8 boxes; fold test-case lists into the closing test box. Keep each original ticket's header style (`# NN: title`, What to build, Scope with the amendment date, Blocked by, `**Status:** ready-for-agent`, grouped boxes). No host names, IPs (198.51.100.7 only), client names, personal e-mail, absolute home paths. Keep `[R..]` tags on boxes as now.

## The contract (use these names exactly; every ticket must agree)

**boss_review.py exit codes:** 0 GO posted (and `--waive` recorded); 2 usage, identity mismatch, invalid `--track` name; 3 NO-GO posted; 4 no verdict; 5 `--waive` refused (09); 6 head moved; 7 infrastructure failure (below).

**Identity and reads (finding 9, 14):** `gh pr view N --repo R --json number,url,headRefOid,baseRefName`. Identity holds iff `number == N` and the URL path is `/<owner>/<repo>/pull/<N>` with owner and repo compared case-insensitively with `--repo`; else exit 2, nothing claimed, nothing posted. `gh pr view` non-zero, not JSON, or a field missing: exit 7, nothing claimed. Every `gh pr` call carries `--repo`; every `gh api` endpoint starts `repos/<owner>/<repo>/` with names that match `^[A-Za-z0-9._-]+$`; both asserted from the stub's call log (02 and 04).

**Rounds (finding 13):** the review runs first. At the end of every run (GO, NO-GO, no verdict, head moved) the command takes a flock on `pr<N>/.lock` (0600), re-reads the live head, claims the next free `round<NN>.json` with `O_CREAT|O_EXCL`, appends this run's attempts to `attempts.jsonl` (each line now has the round number), writes `round<NN>.out`, posts, then replaces the claimed file with the full JSON by temp file and rename, and releases the lock. So numbers follow posting order; "highest wins" means "last posted verdict". Test: the review that starts first and finishes last gets the higher number and its comment is posted last.
- Round JSON fields: repo, pr, round, head_sha, base, reviewer, model, `kind` (`codex` | `provisional` | `waived`), verdict (`GO` | `NO-GO` | null), `status` (`posted` | `head-moved` | `no-verdict` | `post-failed` | `list-failed`), author, ts, attempts. `kind` is `codex` for a Codex answer or a Codex-only run, `provisional` once the fallback ran.
- Exit 7 cases and their record: `gh pr view` failed (nothing claimed); round files unwritable (nothing posted); `gh pr comment` failed (round `post-failed`, verdict kept in the JSON); provisional entry not written or not read back (06: round `list-failed`, nothing posted). A crash between claim and final write leaves an empty claimed file; the gate treats it as `bad-record` and the next round supersedes it.
- 02 posts a minimal comment: `Codex review N (run by <name>)`, head SHA, verdict, no free text. 07 adds the findings lines and redaction (so 02 can leak nothing). 07 owns the fence and the skill text.
- Constants in `policy.py`: `REVIEW_CODEX_TIMEOUT = 600`, `REVIEW_FALLBACK_TIMEOUT = 600` (a Codex review of this plan took 8 min). 03 adds an elapsed-time test with 1-second test values: a sleeping Codex stub, total elapsed under the sum of the test timeouts plus slack.

**Disk layout** (unchanged): `$CLAUDE_CONFIG_DIR/pm/reviews/<owner>/<repo>/pr<N>/round<NN>.{json,out}` 0700/0600; `pm/reviews/attempts.jsonl`; `pm/reviews/merges.jsonl` (04).

**tracker.py (05, finding 5):** `update(path, fn, deadline)` returns `"done"`, `"done (no change)"` (fn returned None) or `"failed: <reason>"` (lock held past the deadline, the file changed 3 times, OSError name); never raises for those. `add_line(path, title, line, tag, deadline)` returns what `tracker_add` returns today (`"done"`, `"done (already there)"`, `"failed: ..."`). `boss-jev.py`'s `tracker_add` keeps `in_pm` and `regular_mine` and calls `add_line`.

**review() signature** (02 defines the base, 05 adds `track`, 10 adds the last two): `review(..., track: str | None = None, head_sha: str | None = None, allow_fallback: bool = True)`. `track` is the CLI's `--track T`; invalid name (not `boss_store.valid_track`, which is the regex plus no `..`, as `boss-tracker` uses): CLI exit 2, function `ValueError`; a valid name whose tracker is not a regular file under `pm/`: stderr note, no health sync, result unchanged.

**Blocker (05):** marker id `cd` plus twelve digits (`%y%m%d%H%M%S`, 14 of the 16 characters), "open" means a line under the first `## Open blockers` whose id matches `^cd[0-9]{12}$` and has no `cleared=`. The raising function takes an injectable `now`; test: two outages in the same minute at different seconds give two ids, both lines present. Everything else in 05's raising and clearing boxes stays as written (eight processes give one line; `scan_marker`, `validate`, `blockers_range`; ladder rung 5 test; clear once).

**Owner choice (09, finding 8):** line in Decisions in force via `boss-tracker append`: `- [codex-choice <blocker id>] <wait|accept-fallback|tests-alone> - <ts>`. `codex_health.py --choice --track T` prints `no-blocker` (exit 2), `none` (exit 1) or the recorded choice (exit 0) for the open blocker's id. The skill: run it before asking; ask through `AskUserQuestion` only on exit 1. Restart test per answer in a separate process; a choice line for a cleared blocker's id does not count for a new one. `--waive` needs an open blocker, `tests-alone` recorded for its id, `--checkout` HEAD equal to the live head (re-read), and the test command exiting 0; its box otherwise as in the current 05 line 29, with `kind: waived`, `reviewer: tests`, exit 5 refused. 09 also tests the final merge-rule wording in SKILL.md (once, naming the tests-alone case).

**08 merge rule wording (finding 3):** "a Codex GO on the head that merges may merge; a GO that is not Codex's (a provisional fallback review, or the owner's merge on tests alone) may merge only on a branch the repo marks non-deploying, which `boss_merge.py` decides; anything else does not merge". Finding 2 fix in 08: a `claude` stub that rejects the model id gives no verdict, exit 4, nothing posted, no record that reads as a verdict, no "Opus" label anywhere; the model id the stub rejected may appear only in the private `attempts` of `round<NN>.json`.

**03 `--check-fallback` (finding 1):** the decision (init event lists exactly `Glob`, `Grep`, `Read`; no MCP servers; the policy model id; exit 0 else 1) is tested with a `claude` stub that prints recorded stream-JSON fixtures: one pass, and one fail each for an extra tool, an MCP server, a wrong model. The real call is an optional manual smoke check, not a box's pass condition.

**06 (finding 5, 16):** the entry is written with `tracker.update`; a result other than `done`, or an entry that does not read back, means nothing is posted, round `list-failed`, exit 7. A `gh pr comment` failure after a good entry leaves the entry (the recheck will clear it); say so. Removal: a posted `kind: codex` GO round with number above the entry's `round=` AND `head_sha` equal to the entry's `head=`; for an OPEN PR also a posted Codex GO on the PR's live head (the entry's head no longer merges). A Codex GO on a later head never removes the entry of a merged PR. Everything else in the current 06 lines 13 to 14 stays (key `[prov owner/repo#N]`, replace on new head, no track no fallback).

**10:** the current 06 lines 18, 22, 23, 27 and the matching tests, unchanged in substance; `DISPATCH`/`NO-GO` print lines, `fx<8 hex>` blocker, detached worktree, `--list` exit codes, release stop. Its closing box keeps the six cases of the current 06 line 31 that belong to it.

**04 (findings 10, 11, 12, 14):**
- Command box: as now, but `every gh pr call carries --repo; every gh api endpoint starts repos/<owner>/<repo>/`. After `gh pr merge` returns 0 the gate re-reads the PR (`gh pr view --json baseRefName,state`); a base other than the one checked, or an unreadable PR: exit 5, reason `base-changed` or `unverified`, `boss-alert 0`. Test: the stub answers base A before the merge and base B after. The absolute claim is weakened in the ticket text: no API pins the base; the gate detects, it does not prevent, a retarget inside that window.
- Decision box: walk the PR's `round*.json` from the highest number down. A file that is unreadable, not JSON, missing `round`/`head_sha`/`kind`/`verdict`/`status`, whose `round` differs from its file name, or whose `kind`, `verdict` or `status` is outside the known values refuses (3, reason `bad-record`) and is never skipped. A valid file with `status` other than `posted`, or a `head_sha` that is not the live head, is passed over. The first valid posted round on the live head decides: NO-GO refuses (3); GO with kind `codex` allows; GO with `provisional` or `waived` allows only on a listed non-deploying base, else refuse (4). No such round: refuse (3). Rows to test: unreadable newer file, missing field, unknown verdict, unknown kind, unknown status, an older GO under a newer NO-GO, a late NO-GO that finished after a GO (numbered higher), head-moved and no-verdict rounds. Two end-to-end tests with 03/08's and 09's real writers as now.
- Deploy list box: add: `test_paths` when present must be a list of strings, else the file is invalid and every branch counts as deploying; `fnmatch.fnmatchcase`; a test for a string and a mixed list.

**11 (finding 15, 21):** the hard rule pattern `(^|[[:space:]/])gh[[:space:]]([^&|;]*[[:space:]])?pr[[:space:]]+merge|pulls/[0-9]+/merge|mergePullRequest`; every test passes `--why` (`boss-run` exits 2 without it, `boss-run:207`). Tests: `gh pr merge 5 --merge`, `gh --repo o/r pr merge 5`, `gh -R o/r pr merge 5`, `/usr/bin/gh pr merge 5`, `gh api -X PUT repos/o/r/pulls/5/merge`, a graphql call naming `mergePullRequest` all exit 5; `boss_merge.py ...` and `gh pr view 5` are not refused; existing hard-rule tests unchanged. `--test-only-since` box as the current 04 line 22. SKILL.md text states three limits: a hand-typed merge in a shell is outside the gate (only branch protection closes it); a base retargeted between the check and the merge is detected after the fact, not prevented; the gate trusts the repo's `.boss/deploy.json`, so a listed branch that later starts to deploy is outside what the gate can see. Text test finds the command name and each limit.

**Every closing test box (02 to 11):** 01's stub-directory harness with its PATH guard plus `BOSS_TYPESAFE_ENV` pointing at a missing file (no ticket here calls TypeSafe; `boss-jev.py` is the only module that reads that key and a stray call finds none) [R25]. Say it in full in 02, short in the others.

## coverage.md and plan.md

- `coverage.md`: re-map every row to the new ticket and box (use the first-words naming it already uses). Add a column or a closing section "Residual risks" and mark honestly: R3 bounded not removed (a hung Codex costs one timeout per review; absent or failing Codex costs nothing); R4 mitigated (fence, last-message rule, Codex re-review of provisional heads); R8 mitigated (free-text `FINDING:` lines can carry client or proprietary wording no pattern catches; the owner may choose to publish no findings); R12 mitigated by labelling (every non-answer runs the fallback, by plan decision 1); R14 covered for missing, malformed, not listed, PR-edited, and an accepted limitation for stale; R25 gains the TypeSafe clause. Findings 4, 5, 7 of review 1 keep their rows; add a line saying review 3 split the tickets. Also check R1 to R25 each still names a real box after the split.
- `plan.md`: Build order paragraph (the order above, 05 blocked by 02 and 08), the closing "Tickets:" paragraph (01 to 11; "04, 06 split 2026-10-04; 02, 03, 04, 05, 06 split again after review 3 into 07, 08, 11, 09, 10"). Decisions 1 to 4 stay.

## Next steps

1. Write 07, 08, 09, 10, 11 and rewrite 02, 03, 04, 05, 06 from the contract (a cheap subagent can do the mechanical cross-reference grep afterwards: stale "04 calls", "03 and 04", box counts, ticket numbers; keep the writing yourself). Update coverage.md and plan.md. Run `python3 skills/hand-to-boss/frontier.py .scratch/codex-down/issues` (no errors, no cycle); expected: `Ready now: none; Claimed: 01; 02 after 01; 03 after 02; 07 after 02; 08 after 03, 07; 05 after 02, 08; 06 after 05, 08; 09 after 05, 08; 04 after 08, 09; 10 after 06; 11 after 04`.
2. `git status`, then `git add` the ticket, plan and coverage paths by name and `git commit -m "..." -- <paths>` (message only; never `add -A`; never touch 01; never edit a `Claimed by`/`Status` line). Append "Fix commit: <sha>" to the record and commit it.
3. Round 4: copy `brief-codex-3.md` to `brief-codex-4.md` (uncommitted), edit it: list tickets 02 to 11 in "UNDER REVIEW", say the build order is 01, 02, {07,03}, 08, 05, {09,06}, {04,10}, 11, add "Residual risks in coverage.md are owner-visible acceptances: judge whether the table states them truthfully, not whether they are zero". Launch exactly as in round 3 (foreground command with `run_in_background: true`, no `&`, `-c model_reasoning_effort="high"`, `-o` and log in the scratchpad), wait with `timeout 115 bash -c "until [ -s OUT ]; do sleep 5; done"` in a loop, about 8 minutes. Record as `plan-review-codex-4.md` in the same layout (the citation table can go to a haiku subagent with the cites extracted by a short python script).
4. Repeat until GO. Report to the boss (Otilia, `boss-plugin-f2`): GO file, SHAs, findings fixed and rejected, the two things below.

## For the boss (already sent in an interim message; repeat in the final report)

- The split: 5 new tickets, 07 to 11; her goal file `~/.claude/pm/codex-down.goal.md` still says tickets 01 to 06 and `Done: 01 02 03 04 05 06` (lines 4, 7, 11 to 17, 21, 38 to 40); it is hers to update, not mine.
- Residuals 18 to 21 (and 12, 17 in part) are accepted in `coverage.md`, not fixed; the owner may want to look at R8 (publish findings or not).

## Launching and git rules (unchanged)

Shared checkout: never `git checkout`, stash, reset, `add -A`/`.`. Do not push main. Do not commit handoff files or the briefs. Context rule: if you pass 150k, stop at the next boundary (a round written and committed), write `handoff-Birgit-2026-10-04-d.md`, tell the boss.

<!-- boss-handoff: session=a0308173-3843-449a-bf3c-b5d072a7ba21 task=100 repos=/home/tiroir/Projects/boss-plugin unsaved=none -->
