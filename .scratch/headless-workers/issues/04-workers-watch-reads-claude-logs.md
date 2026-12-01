# 04: The workers watch reads background workers through `claude logs`

**Claimed by:** Bilal 2026-12-01 19:05

**Status:** in-progress

**Blocked by:** 01

## What it does

- `routines/boss-workers-watch.sh` reads a ledger worker's screen with `claude logs <id>` (ANSI
  stripped) where it now uses `capture-pane`, so api-error, api-retrying, permission-prompt and
  frozen keep working. at-shell becomes "record gone without a stop by the boss".

## Done when

- [ ] Fixture screens from `claude logs` trigger the same conditions as the pane fixtures
