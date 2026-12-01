# Handoff Bilal, 2026-12-01 (ticket 17)

Task: ticket 17 of track headless-workers (a worker with a refused job id drops off the roster). Dispatched by Kian.

## State

- Done. PR 200 merged as 4342164 (0.38.2); ticket 17 ticked and Status done, pushed to main.
- Ticket 26 filed on main (63adbd4): two far-fetched Codex findings (a nameless refused worker and marks; a notice cut at 12 lines).
- Branch headless-workers/17-refused-roster deleted (local and remote), worktree removed, park cleared. No background task running.

## What changed

A refused row keeps its seat: `Seat.job` empty and `Seat.refused` holds the ledger lines of its sid, `Seat.track` the ledger. `boss_store.JOB_RE` no longer caps length (the 40-character cap is `park.TARGET_RE`'s, applied in `called()`). `team()` returns a fourth value, the refused lines of the boss's own track.

## Lessons

- Two Codex rounds, six then three findings; round 2 repeated a round-1 finding. Class c calls went to Kian, who accepted.
- `boss_review.py --since` takes the full 40-character SHA.
- Main merged twice into the PR before the push (194 and 198 landed meanwhile); conflicts only in CHANGELOG, plugin.json and boss_store.py.
- team-line is retired: no status-line call.

## Open

- Ticket 26 (above). Ticket 05 goes to Piotr or a peer.
