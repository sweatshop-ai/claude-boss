# 05: A background worker opens in a window on demand; skill text

**Claimed by:** Piotr 2026-12-01 21:09

**Status:** in-progress

**Blocked by:** 02

## What it does

- `boss-lifecycle.sh attach <name>` opens a tmux window running `claude attach <id>`; the owner's
  "go answer here" line (tracker, ladder) names that command instead of a pane coordinate.
- Messages from a background worker are attributed by socket or sid, not by `from-name`
  (it carried an auto title in the test).
- `skills/boss/SKILL.md` and `skills/team/SKILL.md`: carrier table, spawn/retire/restart, roster
  and status text cover `bg` workers.

## Done when

- [ ] `attach` tested with a fake `claude`; `test_skill_text.py` passes
- [ ] A reply from a `bg` worker with an auto-title `from-name` is matched to its worker
