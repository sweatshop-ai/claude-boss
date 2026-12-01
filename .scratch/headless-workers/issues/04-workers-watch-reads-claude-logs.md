# 04: The workers watch reads background workers through `claude logs`

**Claimed by:** Bilal 2026-12-01 19:05

**Status:** done (PR 191, merged as 5314614)

**Blocked by:** 01

## What it does

- `routines/boss-workers-watch.sh` reads a ledger worker's screen with `claude logs <id>` (ANSI
  stripped) where it now uses `capture-pane`, so api-error, api-retrying, permission-prompt and
  frozen keep working. at-shell becomes "record gone without a stop by the boss".

## Done when

- [x] Fixture screens from `claude logs` trigger the same conditions as the pane fixtures
  - Evidence: `python3 skills/boss/test_workers_watch.py` on head 9c44dce: "Ran 38 tests, OK";
    CI `pytest: completed success` on the same head.
  - Limit: only the permission dialog and working screen fixtures are a real stream; the API error
    and retry screens are drawn by hand (ticket 09).
