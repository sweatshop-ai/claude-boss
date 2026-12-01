# 24: Merge gate follow-ups 12-14: far-fetched and test findings left by the review

**Claimed by:** Janusz 2026-12-01 20:29

**Status:** done (PR 198, merge be2cc5a, 0.38.1)

**Blocked by:** none

## What it does

From review round 1 of PR 197 (tickets 12, 13, 14). Each needs a hand-edited record or a force-pushed base.

1. (class c) `boss_merge._fix_diff_counts` drops records that fail `_valid` before it picks the round at `since`. If the
   latest round at that head is a clean GO whose `files` field is malformed, an older NO-GO at the same head is picked
   and a later fix pass can count. Pick the round first, then refuse when its record is invalid.
2. (class c) `rounds_out_rule` re-reads the base tip in a request apart from the added lines. A base that takes in part
   of the PR, answers the smaller count and is force-reset to the pinned commit before the second read passes the check
   with a count under 500 that the pinned base would not give. Read the count and the commit in one answer, or add the
   per-file additions of the pinned compare.
3. (class d) `test_a_pr_that_is_not_docs_or_tests_only_keeps_the_limit_of_its_size`, case "no compare": assert that the
   refusal names `compare-failed`, so dropping the explanation fails the test.

## Done when

- [x] A malformed latest round at `since` makes the chain refuse (test)
- [x] The size and the base commit it was counted against come from one read, or the count is the pinned compare's (test)
- [x] The "no compare" case asserts `compare-failed` in the refusal
