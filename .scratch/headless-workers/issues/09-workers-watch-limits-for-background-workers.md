# 09: Limits of the workers watch for background workers

**Claimed by:** Thea 2026-12-02 00:09

**Status:** in-progress

**Blocked by:** 06 (done)

## What it does

Review findings of ticket 04, left until background workers are measured (06):

- A live worker whose `claude logs` never reads (or `claude` missing from the unit's PATH) keeps
  its last condition and raises nothing of its own.
- Only the permission dialog and a mid-turn screen come from a real stream; the API error and
  retry screens in the tests are drawn by hand. Whether `claude logs` keeps only the end of a long
  stream, so that a still dialog could scroll out of it, is not measured.
- The renderer ignores insert, delete and scroll-region sequences and gives a wide character one cell.
- The unit's description and timeout comment, and the `fleet.py` text on `MemoryTmux`, still
  speak of tmux only.
- A tmux pane running a program named `worker-bg` or `worker-gone` collides with the labels the
  script gives ledger rows (PR 191 review round 2).
- With 11 or more reads hanging at once, the shuffle can skip a worker often enough that
  `api-retrying`, five samples in a row, is reported very late (same round). Reading workers with
  a count not yet alerted first would settle it.
- The test of a pane running `bg` checks the alerts only, not that `claude` was never called
  (same round).

## Done when

- [x] Each is fixed with a test, or closed with the reason
  - Fixed with tests: unreadable logs (`unreadable` alert after 5 runs, recovery, kept across a gone session); `worker-bg`/`worker-gone` pane collision; pending-first read order (screen counts, then failing reads); test that claude is never called for a pane named `bg`; renderer insert/delete lines and characters, scroll regions, wide characters; unit and `fleet.py` wording.
  - Closed with the reason: real-stream API error and retry screens, an API error cannot be produced on demand, so they stay hand-drawn. Measured: `claude logs` keeps only the recent tail (35 to 64 KB over six workers that had run an hour or more); a still dialog is whole at the two runs that alert it, a screen still for much longer can scroll out and read as recovered (limit written in `routines/boss-workers-watch.md`).
  - Evidence: `python3 skills/boss/test_workers_watch.py` 47 OK on the merged head; CI pytest on PR 214.
