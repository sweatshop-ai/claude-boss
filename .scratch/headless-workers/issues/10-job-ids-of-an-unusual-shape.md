# 10: The pulse handles a job id of an unusual shape

**Claimed by:** Bilal 2026-12-01 19:49

**Status:** in-progress

**Blocked by:** nothing

## What it does

From the review of PR 190, round 2. The ledger accepts any non-empty job id; every job id seen
from `claude --bg` is 8 hex characters, so neither case occurs today.

- A job id with a character outside letters, digits, `_` and `-` (for example `j7.1`) gets no
  retire command of its own in the pulse's advice.
- A nameless background worker whose job id holds a colon or is over 40 characters is called by
  a name `boss-park` refuses.

One fix for both: the ledger reader refuses a row whose job id is not a plain word of at most 40
characters, and says so.

## Done when

- [ ] A fixture test: such a row never reaches the pulse's commands or park names, and is reported.
