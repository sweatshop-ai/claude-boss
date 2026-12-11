import os

import pytest

import migrate_track as m

TODAY = "2026-01-31"
MARKER = '[ladder id=ab12cd t0=2026-01-02T10:00+01:00 last=0 next=2026-01-02T10:05+01:00 ask="pick one"]'
STATE = "- STATE AT WRAP-UP 2026-01-05: two PRs open"

GOAL = "# Objective — demo\n_Status: OPEN_\n\n## Next, in priority order\n\n1. 01\n"

TRACKER = f"""# demo

## Open blockers

- STATE LINE 2026-01-03 older
{STATE}
  second line of the state

  second paragraph
- the owner picks a colour (q4) {MARKER}
- waiting for a reply

## Pending / next up

## Pending / Codex recheck owed

- PR 7
"""


def make(tmp_path, goal=GOAL, tracker=TRACKER):
    (tmp_path / "demo.goal.md").write_bytes(goal.encode())
    if tracker is not None:
        (tmp_path / "demo.md").write_bytes(tracker.encode())
    return tmp_path


def run(pm, dry_run=False):
    return m.migrate(pm, "demo", dry_run, TODAY)


def pages(pm):
    return (pm / "demo.goal.md").read_text(), (pm / "demo.md").read_text()


def blockers(body):
    return f"# demo\n\n## Open blockers\n\n{body}"


def test_migrates_goal_page_and_tracker(tmp_path):
    pm = make(tmp_path)
    _, notes = run(pm)
    goal, tracker = pages(pm)
    assert "_Status: OPEN_\n\nPriority: Next\n\n## Next" in goal
    assert goal.endswith(f"## State\n\n{STATE}\n  second line of the state\n\n  second paragraph\n")
    assert "two PRs open" not in tracker and "second" not in tracker
    assert "- STATE LINE 2026-01-03 older" in tracker
    assert f"- q4 the owner picks a colour (q4) {MARKER}" in tracker
    assert "## Pending / next up" not in tracker
    assert [n.split(": ", 2)[2] for n in notes] == [
        "- STATE LINE 2026-01-03 older", "- waiting for a reply", "## Pending / Codex recheck owed"]


def test_a_dry_run_writes_nothing_and_a_second_run_changes_nothing(tmp_path):
    pm = make(tmp_path)
    assert "+Priority: Next" in run(pm, dry_run=True)[0] and pages(pm) == (GOAL, TRACKER)
    assert sorted(os.listdir(pm)) == ["demo.goal.md", "demo.md"]
    run(pm)
    before = pages(pm)
    assert run(pm)[0] == [] and pages(pm) == before


@pytest.mark.parametrize("tracker", [
    blockers("```\n- x\n```\n"), blockers("~~~\n- x\n~~~\n"), blockers(f"{STATE} <!-- note -->\n"),
    blockers("````\n"), blockers("- q1 ~~~\n"), "---\n" + TRACKER, TRACKER + "- a\r\n",
    TRACKER + "\n> ## Open blockers\n",
])
def test_a_tracker_that_is_not_plain_is_left_alone(tmp_path, tracker):
    pm = make(tmp_path, tracker=tracker)
    with pytest.raises(m.Refused):
        run(pm)
    assert pages(pm) == (GOAL, tracker.replace("\r\n", "\n"))


@pytest.mark.parametrize("goal", [
    GOAL.replace("OPEN", "MET"), "# x\n<!--\n_Status: OPEN_\n-->\n_Status: MET_\n",
    "# x\n```\n_Status: OPEN_\n```\n", "# x\nStatus - MET\n_Status: OPEN_\n",
    GOAL + "\n```\nnever closed\n", GOAL + "\n<!-- never closed\n",
    GOAL.replace("_Status: OPEN_", "_Status: OPEN_ <!--\nnote -->"),
    GOAL + "\n````\n````\n", GOAL + "\n~~~\n~~~\n", "---\n" + GOAL, GOAL + "\r\n",
])
def test_a_goal_page_that_cannot_take_the_lines_is_left_alone(tmp_path, goal):
    pm = make(tmp_path, goal=goal)
    with pytest.raises(m.Refused):
        run(pm)
    assert pages(pm) == (goal.replace("\r\n", "\n"), TRACKER)


def test_a_comment_further_down_the_goal_page_is_fine(tmp_path):
    goal = GOAL + "\n```mermaid\na --> b\n```\n- x<!-- sheaf-comment\nnote\n-->\n"
    pm = make(tmp_path, goal=goal)
    run(pm)
    assert STATE in pages(pm)[0]


def test_a_state_section_already_there_takes_nothing(tmp_path):
    goal = GOAL.replace("_Status: OPEN_", "_Status: PAUSED_\n\nPriority: Now") + "\n## State\n\n- x\n"
    pm = make(tmp_path, goal=goal, tracker=blockers(f"{STATE}\n"))
    diff, notes = run(pm)
    assert diff == [] and pages(pm) == (goal, blockers(f"{STATE}\n")) and notes


def test_placeholder_state_without_a_wrap_up_line(tmp_path):
    pm = make(tmp_path, tracker=None)
    run(pm)
    assert f"- STATE LINE {TODAY} No wrap-up line" in (pm / "demo.goal.md").read_text()


def test_a_newest_wrap_up_with_a_marker_moves_no_older_one(tmp_path):
    body = f"- STATE 2026-01-01 old\n- STATE 2026-01-05 q4 {MARKER}\n"
    pm = make(tmp_path, tracker=blockers(body))
    run(pm)
    assert "- STATE 2026-01-01 old\n" in pages(pm)[1] and "STATE 2026-01-05" in pages(pm)[1]
    assert "STATE 2026-01" not in pages(pm)[0].replace(f"STATE LINE {TODAY}", "")


def test_the_line_check():
    two = "- q1 a\n- q2 b\n"
    for args in [("g\n", "g\n", two, "- q1 a\n", []), ("g\n", "g\n", two, two + "more\n", []),
                 ("g\n", "g\n", f"{STATE}\n", "", [STATE]), ("g\nh\n", "g\n", "", "", [])]:
        with pytest.raises(m.Refused):
            m.check_lines(*args, {}, [])
    m.check_lines("g\n", f"g\n{STATE}\n", f"{STATE}\n", "", [STATE], {}, [])


def test_a_failed_tracker_rename_puts_the_goal_page_back(tmp_path, monkeypatch):
    pm = make(tmp_path)
    replace = os.replace

    def fail(src, dst):
        if str(dst).endswith("demo.md"):
            raise OSError("disk full")
        replace(src, dst)

    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(m.Refused):
        run(pm)
    assert pages(pm) == (GOAL, TRACKER)
    assert not [n for n in os.listdir(pm) if n.startswith(".boss-tracker-")]


@pytest.mark.parametrize("edited", ["demo.goal.md", "demo.md"])
def test_a_page_edited_during_the_run_stops_it(tmp_path, monkeypatch, edited):
    """The edit lands while the new goal page is being written, just before its rename."""
    pm = make(tmp_path)
    chmod = os.chmod
    later = {"demo.goal.md": GOAL, "demo.md": TRACKER}[edited] + "- written meanwhile\n"

    def edit(path, mode):
        chmod(path, mode)
        if "## State" in open(path).read():
            (pm / edited).write_text(later)

    monkeypatch.setattr(os, "chmod", edit)
    with pytest.raises(m.Refused, match=f"changed during migration: {edited}"):
        run(pm)
    assert (pm / edited).read_text() == later
    assert pages(pm) == ((later, TRACKER) if edited == "demo.goal.md" else (GOAL, later))


@pytest.mark.parametrize("name", ["demo.goal.md", "demo.md"])
def test_refuses_a_symlink(tmp_path, name):
    pm = make(tmp_path)
    (pm / name).rename(pm / "other")
    (pm / name).symlink_to(pm / "other")
    with pytest.raises(m.Refused):
        run(pm)
    assert (pm / "other").read_text() in (GOAL, TRACKER)


def test_cli_follows_the_config_dir_and_names_a_skipped_track(tmp_path, monkeypatch, capsys):
    (tmp_path / "pm").mkdir()
    make(tmp_path / "pm", tracker=blockers("```\n```\n"))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))
    assert m.main(["demo", "--dry-run"]) == 1
    assert capsys.readouterr().out.startswith("skipped demo: ")
    make(tmp_path / "pm", tracker=None)
    (tmp_path / "pm" / "demo.md").unlink()
    assert m.main(["demo", "--now", "--dry-run"]) == 0 and "+Priority: Now" in capsys.readouterr().out
