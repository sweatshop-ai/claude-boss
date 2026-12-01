# Handoff Mateus (was Bilal), 2026-12-02 (ticket 06)

Task: ticket 06 of track headless-workers, the measurement of bg workers against pane workers. Dispatched by Kian.

## State

- Done. PR 202 merged as b8a4e2d (0.38.7): a session whose first text opens with a boss dispatch line counts as that track's first dispatch (pseudo-socket `spawn:<sid>`).
- Result written: `.scratch/headless-workers/06-result.md` (main 8335e70), rendered with sheaf; ticket 06 Status done. Accepted by Kian; the flip decision is the owner's.
- Tickets 30 (bg names, handoff names) and 31 (check reported closes against main) filed on main, not blocked.
- Branch headless-workers/06-bg-attribution and its worktree deleted. No background task running.

## Numbers (bg 10 tickets vs pane 6, all Sonnet)

Cost per ticket 905,516 vs 847,522 units; elapsed per ticket 9.8 vs 19.2 min; boss messages per ticket 3.3 vs 2.8. Scan scripts were in the scratchpad (scan.py, det.py), not kept; the method is in the result page.
