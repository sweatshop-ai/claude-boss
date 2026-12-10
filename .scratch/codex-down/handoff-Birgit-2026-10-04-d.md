# Handoff: task #100 (codex-down), part d. Round 6 answered NO-GO and is fixed; round 7 not yet launched

Written 2026-10-04 ~01:35 by Fabio (Birgit's replacement after part c), at the boss's 150k rule, at a boundary: round 6 is recorded and committed. Checkout `/home/tiroir/Projects/boss-plugin`, branch `main`, shared, nothing deploys, nothing pushed. Read this file only; the dispositions are in `.scratch/codex-down/plan-review-codex-{4,5,6}.md`.

## What the boss asked (task #100, dispatch from Otilia, `boss-plugin-f2`)

Write the round-3 fixes and the 02 to 11 split (done), run `frontier.py` (done, prints exactly the expected graph), then Codex rounds on a narrowed scope until **GO**: (a) the structure (the split, the Blocked-by graph, the coverage table R1 to R25 and findings 4/5/7 mapped to ticket boxes) and (b) ticket 02 in full. Tickets 03 to 11 get their own Codex round just before each is built, by its builder. GO on that scope finishes the task. Ticket 01 is Anouk's: never touch it. Residuals R4, R8, R12, R14 are "residual, owner decision pending" in `coverage.md`; ticket 07's comment box says "findings are published after the redaction pass and the 20 × 300 cap". The boss will message the owner's answer on R8 and the others; adjust if it differs.

## State

| Round | Result | Record | Fix commit |
|---|---|---|---|
| 3 | NO-GO, 23 findings | `plan-review-codex-3.md` | `385f71c` |
| 4 | NO-GO, 11 findings (scope: structure + 02) | `plan-review-codex-4.md` | `17be14e` |
| 5 | NO-GO, 3 findings | `plan-review-codex-5.md` | `0853b63` |
| 6 | NO-GO, 8 findings | `plan-review-codex-6.md` (commit `433a007`) | `6d5b81c` |
| 7 | NOT RUN. Next step | | |

All findings so far were real or partly real; none rejected. Each round found new detail in ticket 02 (no repeat of a fixed finding); no round raised the Blocked-by graph, ticket sizes (02 has 8 boxes, 05 has 8, the rest 4 to 6) or the privacy check after round 4. Frontier output (checked after every fix commit): `Ready now: none; Claimed: 01; 02 after 01; 03 after 02; 07 after 02; 08 after 03, 07; 05 after 02, 08; 06 after 05, 08; 09 after 05, 08; 04 after 08, 09; 10 after 06; 11 after 04`.

## The decisions taken in rounds 4 to 6 you must not undo

- 02 defines `review(repo, pr, checkout, author, *, codex_timeout, io_timeout) -> ReviewResult` with an outcome table for every field; the chain runs in a child process with `cwd=--checkout`; `repo_key(repo)` (lowercased `owner/repo`) is the key for paths, lock, records and 06's tag; head AND base are re-read under the lock and a change is exit 6 / `head-moved`; the five write seams (`open_lock`, `claim_round`, `append_attempts`, `write_out`, `replace_record`) are patched in tests; modes are tightened when wider.
- 04 refuses a `post-failed` NO-GO (3, `unposted-no-go`), passes over a `post-failed` GO, and passes over a round whose `base` is not the live base.
- 08: the fallback is **opt-in** (`allow_fallback` default false, CLI `--fallback`) until 06 makes it default when a usable `--track` exists. So the effective fallback arrives with **06**, and R1's pause in the boss's goal file (`~/.claude/pm/codex-down.goal.md`, "Pause when", still says "before 03 lands") must say **06**. `coverage.md` R1 is stated as "pending ... until the goal file's line says 06"; Codex accepted that wording. The boss has been told 08 in an interim message and must be told 06 now.
- Coverage: R13 and R21 are "mitigated" with residual rows (new after the owner's list of four), R3, R5, R15 are "bounded"; every R-row cites a box by its real first words (a script check: every quoted fragment in the table must occur in the named ticket file; run it again after any ticket edit).

## Next steps

1. `git status` (expect only `brief-codex-*.md`, `handoff-*.md` untracked). Copy `brief-codex-6.md` to `brief-codex-7.md` and change its "THIS IS ROUND 6" paragraph: rounds 4, 5, 6 records, round-6 fixes in `6d5b81c`, "check that each fix landed and holds, do not repeat fixed findings, look for what the fixes broke; R1 is pending on purpose and says 06; R13/R21 are residual rows".
2. Launch exactly: `cd /home/tiroir/Projects/boss-plugin && codex exec -s read-only --skip-git-repo-check -c model_reasoning_effort="high" -o <scratchpad>/codex7-out.md "$(cat .scratch/codex-down/brief-codex-7.md)" < /dev/null > <scratchpad>/codex7.log 2>&1` as a Bash call with `run_in_background: true` (no `&`). Check the log has content within a minute (it prints the prompt). It answers in 6 to 9 minutes; wait with `timeout 115 bash -c "until [ -s OUT ]; do sleep 5; done"` in a loop. Two properly launched runs with no answer: tell the boss at once.
3. Judge each finding against the ticket text (verify by printing the cited line with `git show <reviewed-sha>:<path>`), fix, commit by path (`git add <paths>`, `git commit -m "..." -- <paths>`, message only, no Co-Authored-By; never `add -A`, never touch 01), write `plan-review-codex-7.md` in the same layout as 6 (verbatim answer, citation table VERIFIED/NOT FOUND, disposition, "Fix commit: <sha>"), commit it.
4. Repeat until GO. If rounds keep finding new 02 detail without converging after round 8 or 9, tell the boss and propose cutting the review to ticket 02 plus the structure only (that is already the scope).
5. At GO: report to Otilia (`SendMessage` to `Otilia`; fall back to `boss-plugin-f2`): the GO record file, all commit SHAs (list in the table above, plus the first fix commit's siblings `8b08f1a`, `9f2dc53`, `08655f3`), the frontier output, findings fixed and rejected with why (summarise from the three records), and the goal-file line to change (03 → 06).

Git rules unchanged: shared checkout, never `git checkout`/stash/reset/`add -A`, do not push main, do not commit handoff files or briefs. Context rule: past 150k, stop at the next boundary, write `handoff-Birgit-2026-10-04-e.md`, tell the boss.

<!-- boss-handoff: session=15b48170-588f-4b8e-ab39-a103a7d1c3f8 task=100 repos=/home/tiroir/Projects/boss-plugin unsaved=none -->
