# 14: the size `--rounds-out` reads is not pinned to the base's commit

**Claimed by:** Janusz 2026-12-01 20:12

**Status:** done (PR 197, merge 1e9c6c9, 0.37.1)

**Blocked by:** none

## What it is

`boss_merge.read_additions` checks that its answer still names the head and base branch being decided, not the
base's commit. If the base takes in an earlier commit of the PR between the two reads, the added lines shrink
and a dry run (and the PR comment of a live run) can call a PR mergeable that was over its limit against the
tip first read. A live run still refuses the merge with `base-moved`. Found by review round 3 of PR 192.

## Done when

- [x] The decision's size is the one against the base commit the gate pins, or a moved base is refused before
      anything is posted (test)
