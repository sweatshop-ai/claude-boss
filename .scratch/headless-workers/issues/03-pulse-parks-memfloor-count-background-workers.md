# 03: Pulse, parks and memory floor count background workers

**Claimed by:** Otilia 2026-12-01 19:05

**Status:** done (PR 190, merged ed49e61)

**Blocked by:** 01

## What it does

- `boss-pulse.py` `team()` and `worker_statuses()` include ledger workers, status from the peer
  record (busy, idle, waiting).
- `park.py` finds a background worker by name, so a `worker:<name>` park does not wake at once.
- `memfloor.py` adds the RSS of ledger pids.

## Done when

- [x] Fixture tests: an idle `bg` worker gets the idle nudge, a busy one does not; a park on a
      `bg` worker holds; memfloor counts its RSS
