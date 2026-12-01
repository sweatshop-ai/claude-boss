# 17: A worker with a refused job id drops off the roster

**Claimed by:** Bilal 2026-12-01 20:52

**Status:** done (PR 200, merge 4342164, 0.38.2)

**Blocked by:** nothing

## What it does

From the reviews of ticket 10 (PR 195). A ledger row with a job id that is not a plain word is not listed,
and only the pulse of the track's boss says so. No such id has been seen: `claude --bg` gives
8 hex characters.

- A park on `worker:<name>` of such a worker wakes as finished while it may still run.
- A concierge with such a row is not seen, so a second one can be spawned.
- The workers watch no longer watches an id over 40 characters.
- `boss-lifecycle.sh list` says nothing of the refused row.
- The team size and the memory estimate leave the worker out, so a spawn can pass the cap or the
  memory floor.
- While any row is refused, no worker is spawned for an unmarked NEXT item.
- The refusals are read apart from the roster; a row corrected between the two reads can get its
  marked item handed out again.
- The advice to remove the reported line brings back an older valid row of the same sid.
- Only the first 12 refused lines are named, without saying there are more.

One way out: keep the seat in the roster and withhold only the job id from commands and park names.

## Done when

- [x] A fixture test for each case above. Evidence: test_fleet (40), test_boss_pulse (73), test_pulse, test_pulse_block, test_workers_watch (40) and the bg tests of test_boss_lifecycle pass; PR 200 CI green. Two far-fetched findings went to ticket 26.
