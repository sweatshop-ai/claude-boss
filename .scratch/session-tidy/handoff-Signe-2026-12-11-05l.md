# Handoff #05l: four faults from the live /tidy run of 2026-12-11 (Signe)

## State
Done. `tiroir/claude-code-config` main is at 9e83c0b (acae313, 404288d, 9e83c0b), pushed; the checkout
`/home/tiroir/.claude` is fast-forwarded to it. The repo ran no CI check (total_count 0). Nothing real was
closed, stopped or messaged. All `test_tidy_*.py` files pass: 324 tests, 29 of them in the new `test_tidy_run05l.py`.

## Faults
1. Keep-uncommitted is detected for the owner's instruction, "asked/told not to", "keep it uncommitted",
   "deliberately/on purpose". The save is not offered and "Keep open" is recommended.
2. `saved` reads `messages` in `save-asked.json` (`--replies`); a reply with no sha or with a refusal ends the wait,
   and the refusal is the reason. SKILL.md step 10 matches.
3. `WORKER: none…` and `OPEN: … none open` produce no row.
4. A blocked or waiting worker with an owner is "waiting on its boss <name>: <job detail>", never an owner row.

## Source of "input needed"
`claude agents --json --all` reported `blocked` (the survey maps it to `waiting`). It gave no `waiting_for`, so
tidy_merge and tidy_close printed their fallback "input needed". The survey did not read the job's `detail`; it
reads `needs` or `detail` from `jobs/<id>/state.json` now.

## Choices where the brief left room
- Any waiting state of an owned worker, a real AskUserQuestion included, shows as waiting on its boss.
- A reply to the question of step 3 that arrives late does not count as the save reply.
- A WORKER line with a session id is a worker even when its name is "none".
- A boss named as its own boss entry is asked about as the owner's (found while fixing fault 3: it withheld
  Sorin's question).

## Review (one round)
- Standards: no hard violation. Judgement calls fixed except the overlap of two SKILL.md table rows, which now
  states the exception.
- Spec: missed phrasings and a dotted-filename regression, all fixed.
- Codex (gpt-6.2-sol, high): 5 P2 and 2 P3, all verified and fixed, with one limit left: the end of the wait still
  reads any 7 to 40 hex characters as a sha, so "ticket 12345678" in a reply with no refusal word would keep
  waiting until the 5 minutes end. Output: /tmp/codex-review-session-tidy-05l-20261211T155916-2980409-review.txt

## Not verified live
The replay used the run's survey.json, which predates the job `detail` field: Tiago and Rania show "no reason
recorded" there. The next real /tidy run is the first to show the detail. No save reply was exchanged live.

## Left on disk
Worktree `/home/tiroir/.claude/.claude/worktrees/session-tidy-05l` (branch session-tidy/05l, merged).
