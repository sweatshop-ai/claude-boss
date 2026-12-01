# 12: `--rounds-out` asks three rounds of a docs-only or tests-only PR

**Claimed by:** Janusz 2026-12-01 20:12

**Status:** done (PR 197, merge 1e9c6c9, 0.37.1)

**Blocked by:** none

## What it is

`boss_merge.py --rounds-out` takes its round limit from added lines and `--sensitive`: 1 under 100 lines,
else 3. The review-by-risk rule gives a docs-only or tests-only PR at most one pass, so such a PR of 100
lines or more whose one round is a NO-GO of minor findings is refused with `rounds-left`. The gate refuses
more than the rule does, never less. Found by review round 1 of PR 192.

## Done when

- [x] A PR whose own files are all docs or tests (the gate's own classification) has a limit of one round (test)

## For the owner: the count against review-by-risk rule 3

SKILL.md "Review by risk" rule 3 gives a second round only after a class a or b finding. A PR of 100 lines
or more, or a sensitive one, whose first round brings only c or d findings is owed no further round, yet
`--rounds-out` answers `rounds-left`. Decided for now (2026-12-01): the gate keeps ticket 08's wording and
stays stricter than the policy. Open: whether classing every finding c or d ends the review for the gate too.
