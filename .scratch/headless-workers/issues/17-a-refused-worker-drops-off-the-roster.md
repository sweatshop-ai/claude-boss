# 17: A worker with a refused job id drops off the roster

**Status:** open

**Blocked by:** nothing

## What it does

From the review of ticket 10. A ledger row with a job id that is not a plain word is not listed,
and only the pulse of the track's boss says so. No such id has been seen: `claude --bg` gives
8 hex characters.

- A park on `worker:<name>` of such a worker wakes as finished while it may still run.
- A concierge with such a row is not seen, so a second one can be spawned.
- The workers watch no longer watches an id over 40 characters.
- `boss-lifecycle.sh list` says nothing of the refused row.

One way out: keep the seat in the roster and withhold only the job id from commands and park names.

## Done when

- [ ] A fixture test for each of the four cases above.
