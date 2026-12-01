# 01: The fleet sees background workers

**Claimed by:** Piotr 2026-12-01 18:05

**Status:** in-progress

**Blocked by:** None

## What it does

- `fleet.view()` takes workers from two sources: panes (as today) and live peer records with
  `kind: "bg"` whose session id is in the boss's worker ledger.
- The ledger replaces the `@boss_pane` stamp for a background worker: `pm/<track>.bg-workers`
  (one JSON line per worker: sid, jobId, name, cwd, model, role, spawned_at), written by spawn.
- A Seat for a background worker has no pane coordinate; it carries the jobId instead.

## Done when

- [ ] A fixture registry with one pane worker and one `bg` worker in the ledger gives both in
      `workers()` and `owned()`; a `bg` session not in the ledger is not owned
- [ ] A ledger row whose record is gone reads as gone, not as idle
