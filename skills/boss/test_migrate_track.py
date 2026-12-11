import pytest

import migrate_track as m

TODAY = "2026-01-31"
MARKER = '[ladder id=ab12cd t0=2026-01-02T10:00+01:00 last=0 next=2026-01-02T10:05+01:00 ask="pick one"]'

GOAL = """# Objective — demo
_Status: OPEN_

## Next, in priority order

1. 01
"""

TRACKER = f"""# demo

## Open blockers

- STATE LINE 2026-01-03 older
- STATE AT WRAP-UP 2026-01-05: two PRs open
  second line of the state
- the owner picks a colour (q4) {MARKER}
- waiting for a reply

## Pending / next up

## Pending / Codex recheck owed

- PR 7

## Decisions in force

- keep it
"""


def make(tmp_path, goal=GOAL, tracker=TRACKER):
    (tmp_path / "demo.goal.md").write_text(goal)
    if tracker is not None:
        (tmp_path / "demo.md").write_text(tracker)
    return tmp_path


def run(pm, dry_run=False):
    return m.migrate(pm, "demo", dry_run, TODAY)


def test_migrates_goal_page_and_tracker(tmp_path):
    pm = make(tmp_path)
    _, notes = run(pm)
    goal = (pm / "demo.goal.md").read_text()
    tracker = (pm / "demo.md").read_text()

    assert "_Status: OPEN_\n\nPriority: Next\n\n## Next" in goal
    assert goal.endswith("## State\n\n- STATE AT WRAP-UP 2026-01-05: two PRs open\n  second line of the state\n")
    assert "two PRs open" not in tracker and "second line" not in tracker
    assert "- STATE LINE 2026-01-03 older" in tracker
    assert f"- q4 the owner picks a colour (q4) {MARKER}" in tracker
    assert "## Pending / next up" not in tracker
    assert "## Pending / Codex recheck owed\n\n- PR 7\n" in tracker
    assert [n.split(": ", 2)[2] for n in notes] == [
        "- STATE LINE 2026-01-03 older", "- waiting for a reply", "## Pending / Codex recheck owed"]


def test_a_second_run_changes_nothing(tmp_path):
    pm = make(tmp_path)
    run(pm)
    before = [(pm / n).read_text() for n in ("demo.goal.md", "demo.md")]
    diff, _ = run(pm)
    assert diff == []
    assert [(pm / n).read_text() for n in ("demo.goal.md", "demo.md")] == before


def test_a_run_stopped_after_the_goal_page_finishes_on_the_next(tmp_path):
    pm = make(tmp_path)
    run(pm)
    (pm / "demo.md").write_text(TRACKER)
    run(pm)
    assert "two PRs open" not in (pm / "demo.md").read_text()
    assert (pm / "demo.goal.md").read_text().count("two PRs open") == 1


def test_dry_run_writes_nothing(tmp_path):
    pm = make(tmp_path)
    diff, _ = run(pm, dry_run=True)
    assert "+Priority: Next" in diff
    assert (pm / "demo.goal.md").read_text() == GOAL
    assert (pm / "demo.md").read_text() == TRACKER


def test_keeps_a_priority_and_a_state_already_there(tmp_path):
    goal = GOAL.replace("_Status: OPEN_", "_Status: PAUSED — waits_\n\nPriority: Now") + "\n## State\n\n- STATE LINE 2026-01-01 x\n"
    pm = make(tmp_path, goal=goal, tracker=None)
    diff, notes = run(pm)
    assert diff == [] and notes == ["left: no tracker file"]


def test_placeholder_state_without_a_wrap_up_line(tmp_path):
    pm = make(tmp_path, tracker="# demo\n\n## Open blockers\n\n- None\n")
    run(pm)
    assert f"- STATE LINE {TODAY} No wrap-up line to start from." in (pm / "demo.goal.md").read_text()


def test_a_state_line_with_a_marker_stays_in_the_tracker(tmp_path):
    tracker = f"# demo\n\n## Open blockers\n\n- STATE 2026-01-05 q4 {MARKER}\n"
    pm = make(tmp_path, tracker=tracker)
    run(pm)
    assert "STATE 2026-01-05 q4" in (pm / "demo.md").read_text()


@pytest.mark.parametrize("status", ["MET", "CLOSED"])
def test_refuses_a_track_that_is_not_open_or_paused(tmp_path, status):
    pm = make(tmp_path, goal=GOAL.replace("OPEN", status))
    with pytest.raises(m.Refused):
        run(pm)
    assert (pm / "demo.md").read_text() == TRACKER


def test_refuses_an_archive_name(tmp_path):
    with pytest.raises(m.Refused):
        m.migrate(tmp_path, "demo.archive", False, TODAY)
