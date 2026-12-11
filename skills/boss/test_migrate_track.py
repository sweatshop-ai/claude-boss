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


STATE = "- STATE AT WRAP-UP 2026-01-05: two PRs open"


def blockers(body):
    return f"# demo\n\n## Open blockers\n\n{body}"


@pytest.mark.parametrize("example", [
    "```\n- STATE 2026-02-01 example\n```\n",
    "<!--\n- STATE 2026-02-01 example\n-->\n",
    "\n## Notes\n\n- STATE 2026-02-01 example\n",
])
def test_an_example_is_not_the_wrap_up(tmp_path, example):
    pm = make(tmp_path, tracker=blockers(f"{STATE}\n{example}"))
    run(pm)
    assert "two PRs open" in (pm / "demo.goal.md").read_text()
    assert "example" in (pm / "demo.md").read_text()


def test_a_marker_under_the_state_line_keeps_the_block(tmp_path):
    pm = make(tmp_path, tracker=blockers(f"{STATE}\n  - q4 ask {MARKER}\n"))
    run(pm)
    assert "two PRs open" in (pm / "demo.md").read_text()


def test_a_second_paragraph_goes_with_the_state_line(tmp_path):
    pm = make(tmp_path, tracker=blockers(f"{STATE}\n  one\n\n  two\n\n- q4 x\n"))
    run(pm)
    assert f"{STATE}\n  one\n\n  two\n" in (pm / "demo.goal.md").read_text()
    assert "two\n" not in (pm / "demo.md").read_text()


def test_a_quote_elsewhere_on_the_page_is_not_the_state(tmp_path):
    pm = make(tmp_path, goal=GOAL + f"\n## History\n\n{STATE}\n\n## State\n",
              tracker=blockers(f"{STATE}\n"))
    run(pm)
    assert (pm / "demo.goal.md").read_text().endswith(f"## State\n\n{STATE}\n")


def test_a_state_heading_with_a_comment_and_an_empty_section(tmp_path):
    head = "## State<!-- sheaf-comment id=c3 status=open -->"
    pm = make(tmp_path, goal=GOAL + f"\n{head}\n", tracker=None)
    run(pm)
    goal = (pm / "demo.goal.md").read_text()
    assert goal.count("## State") == 1 and f"{head}\n\n- STATE LINE {TODAY}" in goal


def test_a_commented_pending_heading_stays(tmp_path):
    pm = make(tmp_path, tracker="## Pending<!-- sheaf-comment id=c1 -->\n")
    run(pm)
    assert "sheaf-comment" in (pm / "demo.md").read_text()


def test_the_first_status_line_decides(tmp_path):
    pm = make(tmp_path, goal="# x\nStatus - MET\n_Status: OPEN_\n")
    with pytest.raises(m.Refused):
        run(pm)


def test_prose_under_open_blockers_is_reported(tmp_path):
    pm = make(tmp_path, tracker=blockers("loose words\n  and more\n"))
    assert len(run(pm)[1]) == 2


@pytest.mark.parametrize("name", ["demo.goal.md", "demo.md"])
def test_refuses_a_symlink(tmp_path, name):
    pm = make(tmp_path)
    (pm / name).rename(pm / "other")
    (pm / name).symlink_to(pm / "other")
    with pytest.raises(m.Refused):
        run(pm)
    assert (pm / "other").read_text() in (GOAL, TRACKER)


def test_default_folder_follows_the_config_dir(tmp_path, monkeypatch, capsys):
    (tmp_path / "pm").mkdir()
    make(tmp_path / "pm")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))
    assert m.main(["demo", "--dry-run"]) == 0
    assert str(tmp_path) in capsys.readouterr().out


@pytest.mark.parametrize("hide", ["```\n{}\n```\n", "<!--\n{}\n-->\n"])
def test_examples_never_count(tmp_path, hide):
    goal = ("# x\n" + hide.format("_Status: OPEN_\nPriority: Now\n## State\n" + STATE)
            + "_Status: OPEN_\n")
    tracker = ("# demo\n\n" + hide.format("## Open blockers") + "\n## Notes\n\n- STATE 2026-02-01 note\n\n"
               + f"## Open blockers\n\n{STATE}\n" + hide.format(f"- q4 x {MARKER}"))
    pm = make(tmp_path, goal=goal, tracker=tracker)
    run(pm)
    page = (pm / "demo.goal.md").read_text()
    assert page.endswith(f"## State\n\n{STATE}\n") and "_Status: OPEN_\n\nPriority: Next" in page
    assert (pm / "demo.md").read_text() == tracker.replace(f"blockers\n\n{STATE}\n", "blockers\n\n")


def test_a_commented_status_does_not_open_a_met_page(tmp_path):
    pm = make(tmp_path, goal="# x\n<!--\n_Status: OPEN_\n-->\n_Status: MET_\n")
    with pytest.raises(m.Refused):
        run(pm)


def test_a_state_line_with_a_comment_on_it_stays(tmp_path):
    body = f"{STATE}<!-- sheaf-comment id=c1\nthe note\n-->\n"
    pm = make(tmp_path, tracker=blockers(body))
    _, notes = run(pm)
    assert (pm / "demo.md").read_text() == blockers(body) and notes


def test_the_marker_id_is_not_a_question(tmp_path):
    line = f"- a choice {MARKER.replace('ab12cd', 'q123')}\n"
    pm = make(tmp_path, tracker=blockers(line))
    run(pm)
    assert line in (pm / "demo.md").read_text()


def test_each_blocker_section_is_reported_on_its_own(tmp_path):
    pm = make(tmp_path, tracker=blockers("- q4 x\n## Open blockers\n  loose\n"))
    assert len(run(pm)[1]) == 1


def test_a_comment_over_several_lines_higher_on_the_page(tmp_path):
    goal = GOAL + "\n- Updated<!-- sheaf-comment id=c1\nnote\n-->\n"
    pm = make(tmp_path, goal=goal, tracker=blockers(f"{STATE}\n"))
    run(pm)
    assert STATE in (pm / "demo.goal.md").read_text()
    assert STATE not in (pm / "demo.md").read_text()
