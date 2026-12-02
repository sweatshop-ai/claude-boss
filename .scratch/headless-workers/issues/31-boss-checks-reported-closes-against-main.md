# 31: boss checks every reported close against the ticket on main

**Claimed by:** Renzo 2026-12-02 00:10

**Status:** done (PR 213, merge e3bac1b)

**Blocked by:** none

## What it does

Found by the ticket 06 measurement (`.scratch/headless-workers/06-result.md`, finding 4). The ticket 27 bg worker reported "pushed 18f9a1e", but that commit only adds ticket 28; the ticket was closed correctly later. A "done" report that the boss accepts without reading the ticket file on `main` can leave a ticket open while the track believes it closed.

**Where it is fixed:** the boss pulse (`skills/boss/boss-pulse.py`, the worker-report path) or the merge step (`skills/boss/boss_merge.py`). The ticket's worker decides which is smaller; the check is the same: for a message that says a ticket is done, read `origin/main:<ticket file>` and compare its `Status` and ticked boxes with the report.

## Done when

- [x] A report naming a ticket as done, with a pushed commit, is checked against the ticket file on `origin/main`; a mismatch (Status not done, or the commit does not touch that ticket) is said to the boss as one line, naming the ticket and the commit (test with a commit that adds a different ticket).
- [x] A report that matches stays silent (test).
