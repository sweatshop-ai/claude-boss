# 13: the fix-diff check looks only one round back

**Claimed by:** Janusz 2026-12-01 20:12

**Status:** done (PR 197, merge 1e9c6c9, 0.37.1)

**Blocked by:** none

## What it is

`boss_merge._fix_diff_counts` compares a fix round's files with the round at `since` only. If round 1 read
`a.py`, round 2 was a fix pass that added `b.py` (so it did not count), and round 3 is a fix pass that edits
only `b.py`, round 3 counts against round 2's file list and no full round ever read the PR with `b.py`. The
gate has this for a GO and for `--rounds-out` alike. Found by review rounds 2 and 3 of PR 192.

## Done when

- [x] A chain of fix rounds counts only when it goes back to a full round whose files cover every later one (test)
