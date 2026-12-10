# 01: PR 174 (0.30.1, tell the owner only a blocker, a decision or an answer): five MINOR wording gaps found by the Opus recheck

**Claimed by:** Rocco 2026-11-20

**Status:** needs-triage
**Blocked by:** nothing; one small wording PR, or drop

**Requirement:** recheck of the provisional GO on PR 174 (merge 66ac02a1). Codex was at its usage limit until 23:15Z, so one fresh Opus agent reviewed the merged range: GO, no serious defect. These are the MINOR findings.

- `skills/boss/SKILL.md:1110-1124`: routing sends an empty `$ARGUMENTS` (a bare `/boss`) to Phase A, and step 4 now presents only "when the owner asked for `status`". The text does not say whether a bare `/boss` counts as asking, or as the session-start ritual that presents nothing.
- `skills/boss/SKILL.md:513`: the risk-mapping step still says to "tell the owner in a plain message ... a few lines". That is a report, not a blocker, a decision or an answer, and the new section at 1079 does not list it as an exception.
- `skills/boss/SKILL.md:19-36`: the first-reply notices (started as bare `claude`, a `boss-version-gap` line) are not named in the new section's list of things to say. They are things for the owner's hand, so this is a gap in the wording, not a conflict.
- `skills/boss/SKILL.md:1183` and rule 9 ("Restart a finished worker ... and report it"): both fit the "at most one line" allowance, but neither points to the new section.
- `skills/boss/references/incidents.md`: the new entry ends with a trailing blank line.

Checked and agreeing with the new rule: `pulse.py`, `boss-pulse.py` and `boss-compact.py` contain no instruction to present anything to the owner; the P12 blocker path and the recheck line at SKILL.md:719 still agree; version 0.30.1 in `plugin.json` and `CHANGELOG`.
