# 05: A background worker opens in a window on demand; skill text

**Claimed by:** Piotr 2026-12-01 21:09

**Status:** done (PR 199, merge 23edee9, 0.38.3)

**Blocked by:** 02

## What it does

- `boss-lifecycle.sh attach <name>` opens a tmux window running `claude attach <id>`; the owner's
  "go answer here" line (tracker, ladder) names that command instead of a pane coordinate.
- Messages from a background worker are attributed by socket or sid, not by `from-name`
  (it carried an auto title in the test).
- `skills/boss/SKILL.md` and `skills/team/SKILL.md`: carrier table, spawn/retire/restart, roster
  and status text cover `bg` workers.

## Done when

- [x] `attach` tested with a fake `claude`; `test_skill_text.py` passes
  - Evidence: at f03e7bd `python3 -m unittest test_skill_text test_version_gap` gave `Ran 55 tests ... OK`; at fa88331 (main merged in) `test_skill_text test_version_gap test_bash_agreement test_boss_lifecycle.Background` gave `Ran 94 tests ... OK`. The attach tests are in `test_boss_lifecycle.Background` (fake `claude`, stub tmux).
- [x] A reply from a `bg` worker with an auto-title `from-name` is matched to its worker
  - Evidence: `test_a_message_is_placed_by_its_socket_or_session_not_by_the_name_it_carries` (passes in the 94-test run above); `boss-lifecycle.sh who <from>` places a sender by socket, sid or `bg:<job>`, never by `from-name`. Follow-up ticket 25 (peer record gone).
