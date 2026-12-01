# 20: The ladder timer posts no rung for an answered, unread card

**Claimed by:** Noor 2026-12-01 22:54

**Status:** done (PR 207, merge fef41a3)

**Blocked by:** 11

## What it does

From ticket 11, review round 2. `boss-pulse` posts no rung for a blocker whose card is answered,
but `routines/boss_ladder_core.py` (the `[ladder ...]` lines) does not look at cards. The window
is the time between the click and the boss's `--wait` reading it, normally seconds.

## Done when

- [x] The ladder skips a line naming an answered, unread card (test).
