# Handoff: task #100 (codex-down), part e. Round 7 recorded and fixed; spec judged settled; nothing left to run

Written 2026-10-04 by Kaveh (restarted fresh after part d). Checkout `/home/tiroir/Projects/boss-plugin`, branch `main`, shared, nothing deploys, nothing pushed. Everything is committed; only `brief-codex-*.md` and `handoff-*.md` stay untracked, on purpose.

## What the boss asked (dispatch from Otilia, `boss-plugin-f2`)

Round 7 on structure + ticket 02, after marking R4, R8, R12, R14 "accepted by the owner 2026-10-04". A second message added: R13 and R21 are accepted too, and the stop rule is that the agent asking for the review decides whether the reviewer is right. On NO-GO: fix what is right, decline the rest with evidence, decide whether round 8 is needed, and when the spec is settled add a "Settled (Birgit)" section to the last record and report. That replaces a plain GO.

## State

| Step | Commit |
|---|---|
| Coverage: R4, R8, R12, R14 accepted; ticket 07 scope line follows | `c03b83a` |
| Round 7 fixes (6 findings, all real) plus R13 and R21 accepted | `e9394a6` |
| Record `plan-review-codex-7.md`, with the "Settled (Birgit)" section | `ef938dc` |

Round 7: NO-GO, 6 findings, 17 citations verified. Fixes: no command-line fallback switch in 08 (`allow_fallback` stays a `review()` parameter, `main()` sets it only from 06 when `--track` is usable; 04's provisional test calls `review(..., allow_fallback=True, track=...)` in process); 09 re-reads head and base; 02's "highest wins" sentence replaced by "which round decides is 04's scan"; coverage R8 and R12 cite 08's opening words; R8 residual loses the "owner may choose to publish no findings" sentence; R19, R1 and `plan.md` reworded to match. Frontier output unchanged: `Ready now: none; Claimed: 01; 02 after 01; 03 after 02; 07 after 02; 08 after 03, 07; 05 after 02, 08; 06 after 05, 08; 09 after 05, 08; 04 after 08, 09; 10 after 06; 11 after 04`.

Judgement recorded in the record: settled, no round 8. Codex has not re-read `e9394a6`; the only fix with design weight is the move of the fallback's command-line switch from 08 to 06 (interface detail between two tickets, graph and ownership unchanged), which the builders of 08, 06 and 04 confirm in their own rounds.

## Left for others

- The boss's goal file `~/.claude/pm/codex-down.goal.md`: "Pause when" says "before 03 lands" and must say 06. R1 stays "pending" in `coverage.md` until it does.
- Tickets 03 to 11: each builder runs its own Codex round before building, under the same stop rule.
- Ticket 01 is Anouk's and was never touched.

The check script for coverage citations is in the session scratchpad only; its five "bad" lines are four abbreviated fragments ("...") that begin real boxes, checked by prefix.

<!-- boss-handoff: session=8eeeed0e-49f6-4436-9660-9af1cf0bba41 task=100 repos=/home/tiroir/Projects/boss-plugin unsaved=none -->
