# 26: Refused-id roster: far-fetched findings left by the review of PR 200


**Claimed by:** Paloma 2026-12-01 22:28

**Status:** done (PR 203, merge 5479f31, 0.38.5)

**Blocked by:** PR 200 (ticket 17) merged

## What it does

From review rounds 1 and 2 of PR 200 (ticket 17). Both are class c.

1. A live worker with no name whose job id is refused is counted in the team size but has no name in `team()`'s
   list, so the pulse takes the list for complete. A NEXT item marked with a name that worker once went by is read as
   unassigned and can be handed out a second time. Reaching this takes a worker that was marked under one name and
   later lost it. Give such a worker a stable name for the pulse (its session id prefix is not a plain word
   `boss-park` is sure to take, so check that first), or keep the marks of a track whose roster holds a nameless row.
2. The repair notice names at most 12 lines. A worker whose sid has more ledger rows than that loses the instruction
   "remove every line named here": the unnamed rows stay, and the last one keeps the worker in the roster. Name the sid
   when the list is cut, or give the advice per sid.

## Done when

- [x] A fixture test for each case above.
