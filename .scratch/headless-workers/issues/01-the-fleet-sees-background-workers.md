# 01: The fleet sees background workers

**Claimed by:** Piotr 2026-12-01 18:05

**Status:** done (PR 189, merge 61bee27)

**Blocked by:** None

## What it does

- `fleet.view()` takes workers from two sources: panes (as today) and live peer records with
  `kind: "bg"` whose session id is in the boss's worker ledger.
- The ledger replaces the `@boss_pane` stamp for a background worker: `pm/<track>.bg-workers`
  (one JSON line per worker: sid, jobId, name, cwd, model, role, spawned_at), written by spawn.
- A Seat for a background worker has no pane coordinate; it carries the jobId instead.

## Done when

- [x] A fixture registry with one pane worker and one `bg` worker in the ledger gives both in
      `workers()` and `owned()`; a `bg` session not in the ledger is not owned
- [x] A ledger row whose record is gone reads as gone, not as idle

## Evidence

On main at a35da80, `python3 -m unittest -v test_fleet.BackgroundWorkers` in `skills/boss`: 15 ok, with
`test_a_pane_worker_and_a_ledger_worker_are_both_the_bosses`,
`test_a_bg_session_not_in_the_ledger_is_not_owned` (first box) and
`test_a_ledger_row_whose_record_is_gone_reads_as_gone_not_idle` (second box). CI `pytest` on head 3732978: pass.
Merged on the owner's choice with Codex round 3 NO-GO on the two limits filed as ticket 07.
