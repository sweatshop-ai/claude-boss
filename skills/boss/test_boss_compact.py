#!/usr/bin/env python3
"""The compaction restore reaches the model (compact-restore ticket 01).

Run: python3 skills/boss/test_boss_compact.py

Claude Code persists an `additionalContext` over its limit (10.1 KB was refused)
to a file and hands the model a 2 KB preview. The restore therefore carries
inline only what every branch needs (Outcome, Done when, Pause when from the
objective; Roster, Open blockers from the tracker), points at both files for
the rest, and stays under 6 KB.

The fixtures copy the *shapes* of three real goal and tracker pairs (which
sections, in which order, how many bytes each); the words are filler.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
BOUND = 6 * 1024
INLINE = ["## Outcome", "## Done when", "## Pause when", "## Roster", "## Open blockers"]

# (heading, bytes) per section, in file order, measured 2026-11-29.
SHAPES = {
    "alpha": (
        [("## Ticket graph", 4106), ("## Outcome", 252), ("## Done when", 1370),
         ("## Deliverables", 213), ("## Constraints", 1456), ("## Pause when", 483),
         ("## Tickets", 84), ("## Next, in priority order", 529)],
        [("## Roster", 644), ("## Open blockers", 894),
         ("## In flight (notes, not blockers)", 18296),
         ("## Premortem coverage (2026-11-26, R1-R25 + review)", 1330),
         ("## Pending / next up", 956), ("## Decisions in force", 4733),
         ("## Provisional GO", 3506)]),
    "beta": (
        [("## Ticket graph", 6964), ("## Outcome", 245), ("## Done when", 1502),
         ("## Deliverables", 120), ("## Constraints", 1035), ("## Pause when", 300),
         ("## Tickets", 86), ("## Next, in priority order", 724)],
        [("## Roster", 83), ("## Open blockers", 18), ("## Pending / next up", 4474),
         ("## Decisions in force", 415), ("## Provisional GO", 21223),
         ("## Premortem coverage 2026-11-24 (review INCOMPLETE)", 1201)]),
    "gamma": (
        [("## Ticket graph", 4209), ("## Outcome", 226), ("## Done when", 1387),
         ("## Deliverables", 300), ("## Tickets", 100), ("## Constraints", 823),
         ("## Pause when", 280), ("## Next, in priority order", 2496)],
        [("## Roster (2026-11-22 17:15)", 828), ("## Open blockers", 18),
         ("## Decisions in force", 619),
         ("## Premortem 2026-11-25 (R1-R25) -> covering lines", 1332),
         ("## Provisional GO", 22925)]),
}


def section(heading, size):
    """`heading` plus filler lines, `size` bytes in all, each line tagged with the heading."""
    tag = heading[3:].split(" ")[0].lower()
    out, n = [heading, ""], len(heading) + 2
    i = 0
    while n < size:
        line = f"- {tag} line {i}: filler text for the shape of this section."
        out.append(line)
        n += len(line) + 1
        i += 1
    return "\n".join(out) + "\n"


def document(title, shape):
    return f"# {title}\n_Status: OPEN_\n\n" + "".join(section(h, s) for h, s in shape)


def heading_of(name, shape):
    return next(h for h, _ in shape if h.startswith(name))


class CompactRestore(unittest.TestCase):

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="boss-compact-test-"))
        self.home = self.tmp / "home"
        self.pm = self.home / ".claude" / "pm"
        (self.pm / ".boss-sessions").mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def install(self, track, goal=None, tracker=None):
        (self.pm / ".boss-sessions" / SID).write_text(track + "\n")
        if goal is not None:
            (self.pm / (track + ".goal.md")).write_text(goal, encoding="utf-8")
        if tracker is not None:
            (self.pm / (track + ".md")).write_text(tracker, encoding="utf-8")

    def install_shape(self, track):
        goal, tracker = SHAPES[track]
        g, t = document("Objective", goal), document("PM Tracker", tracker)
        self.install(track, g, t)
        return g, t

    def run_hook(self, payload):
        env = dict(os.environ, CLAUDE_CONFIG_DIR="", HOME=str(self.home))
        res = subprocess.run([sys.executable, str(HERE / "boss-compact.py")],
                             input=json.dumps(payload), capture_output=True,
                             text=True, env=env, cwd=self.tmp, timeout=20)
        self.assertEqual(res.returncode, 0, res.stderr)
        return res.stdout.strip()

    def restore(self):
        out = self.run_hook({"session_id": SID, "hook_event_name": "SessionStart",
                             "source": "compact"})
        return json.loads(out)["hookSpecificOutput"]["additionalContext"]

    def test_each_shape_restores_the_inline_sections_under_the_bound(self):
        for track, (goal_shape, tracker_shape) in SHAPES.items():
            with self.subTest(track=track):
                self.install_shape(track)
                ctx = self.restore()
                self.assertLess(len(ctx.encode("utf-8")), BOUND)
                at = -1
                for name in INLINE:
                    shape = goal_shape if name in INLINE[:3] else tracker_shape
                    h = heading_of(name, shape)
                    s = section(h, dict(shape)[h])
                    self.assertIn(s, ctx, f"{h} not verbatim")
                    self.assertGreater(ctx.index(s), at, f"{h} out of order")
                    at = ctx.index(s)
                for absent in ("## Ticket graph", "## Provisional GO",
                               "## Next, in priority order", "## Constraints"):
                    self.assertNotIn(absent, ctx)

    def test_both_files_are_named_with_their_trigger(self):
        self.install_shape("alpha")
        ctx = self.restore()
        tracker, goal = self.pm / "alpha.md", self.pm / "alpha.goal.md"
        self.assertIn(f"Read `{tracker}` before dispatching or answering about a ticket", ctx)
        self.assertIn(f"Read `{goal}` before choosing the next ticket", ctx)
        self.assertIn("The restore is done when you have run `boss-lifecycle.sh list --mine`", ctx)

    def test_the_skill_contents_is_named_for_what_the_compaction_cut(self):
        """compact-restore 02: the skill comes back cut at 20,000 characters."""
        self.install_shape("alpha")
        ctx = self.restore()
        skill = Path(__file__).resolve().parent / "SKILL.md"
        self.assertIn(f"Read `## Contents` in `{skill}` when a section of the skill is not in context", ctx)

    def test_a_missing_section_is_named_as_missing(self):
        goal = document("Objective", [("## Outcome", 200), ("## Done when", 300)])
        tracker = document("PM Tracker", [("## Open blockers", 100)])
        self.install("delta", goal, tracker)
        ctx = self.restore()
        self.assertIn(f"## Pause when\n(missing: {self.pm / 'delta.goal.md'} has no "
                      "`## Pause when` section)", ctx)
        self.assertIn(f"## Roster\n(missing: {self.pm / 'delta.md'} has no "
                      "`## Roster` section)", ctx)
        self.assertLess(ctx.index("## Roster"), ctx.index("## Open blockers"))
        self.assertIn(section("## Open blockers", 100), ctx)

    def test_the_wrap_up_state_on_the_goal_page_is_restored(self):
        goal = document("Objective", [("## Outcome", 200), ("## Done when", 300),
                                      ("## Pause when", 100), ("## State", 120)])
        self.install("delta", goal, document("PM Tracker", [("## Roster", 80)]))
        ctx = self.restore()
        self.assertIn(section("## State", 120), ctx)
        self.assertNotIn("pending", ctx.split("--- delta.goal.md")[0])

    def test_a_heading_that_only_shares_a_prefix_is_not_matched(self):
        goal = document("Objective", [("## Outcomes archive", 200), ("## Outcome_old", 120),
                                      ("## Outcome", 150)])
        self.install("delta", goal, document("PM Tracker", [("## Roster", 80)]))
        ctx = self.restore()
        self.assertIn(section("## Outcome", 150), ctx)
        self.assertNotIn("## Outcomes archive", ctx)
        self.assertNotIn("## Outcome_old", ctx)

    def test_a_heading_inside_a_sheaf_comment_does_not_end_the_section(self):
        thread = ('<!-- sheaf-comment id=c1 by="owner" at=2026-11-24T10:20 status=open\n'
                  "## Outcome quoted in a thread\n-->\n")
        goal = ("# Objective\n\n## Done when<!-- sheaf-comment id=c2 status=open -->\n"
                "- [ ] first criterion\n" + thread + "- [ ] second criterion\n\n"
                "## Outcome\nShip the real thing.\n")
        self.install("delta", goal, document("PM Tracker", [("## Roster", 80)]))
        ctx = self.restore()
        self.assertIn("## Outcome\nShip the real thing.\n", ctx)
        self.assertIn("- [ ] first criterion\n" + thread + "- [ ] second criterion\n", ctx)
        self.assertLess(ctx.index("Ship the real thing."), ctx.index("second criterion"))

    def test_unreadable_files_keep_the_old_message(self):
        self.install("delta")
        ctx = self.restore()
        self.assertIn("(no objective file for delta — run `boss-goal init delta`", ctx)
        self.assertIn(f"(tracker {self.pm / 'delta.md'} could not be read"
                      " — run boss-tracker show delta)", ctx)

    def test_an_inline_set_over_the_bound_is_cut_at_a_line_with_a_pointer(self):
        goal = document("Objective", [("## Outcome", 144), ("## Done when", 3251),
                                      ("## Pause when", 236)])
        tracker = document("PM Tracker", [("## Roster (2026-11-22 17:15)", 681),
                                          ("## Open blockers", 22559),
                                          ("## Decisions in force", 1290)])
        self.install("delta", goal, tracker)
        ctx = self.restore()
        size = len(ctx.encode("utf-8"))
        self.assertLess(size, BOUND)
        self.assertGreater(size, BOUND - 200)
        self.assertTrue(ctx.endswith(f"\n[cut at 6 KB: read {self.pm / 'delta.md'}]\n"), ctx[-200:])
        last = ctx.splitlines()[-3]
        self.assertRegex(last, r"^- open line \d+: filler text for the shape of this section\.$")
        self.assertIn(section("## Pause when", 236), ctx)

    def test_a_cut_inside_the_objective_names_the_objective(self):
        goal = document("Objective", [("## Outcome", 9000)])
        self.install("delta", goal, document("PM Tracker", [("## Roster", 80)]))
        ctx = self.restore()
        self.assertLess(len(ctx.encode("utf-8")), BOUND)
        self.assertTrue(ctx.endswith(
            f"[cut at 6 KB: read {self.pm / 'delta.goal.md'}, then Roster and Open blockers"
            f" in {self.pm / 'delta.md'}]\n"), ctx[-300:])

    def test_other_sessions_and_sources_stay_silent(self):
        self.install_shape("alpha")
        for payload in (
                {"session_id": "11111111-2222-3333-4444-555555555555",
                 "hook_event_name": "SessionStart", "source": "compact"},
                {"session_id": SID, "hook_event_name": "SessionStart", "source": "startup"},
                {"session_id": SID, "hook_event_name": "SessionStart", "source": "resume"},
                {"session_id": SID, "hook_event_name": "PreCompact"}):
            with self.subTest(payload=payload):
                self.assertEqual(self.run_hook(payload), "")

    def test_a_subagent_of_the_boss_gets_no_restore(self):
        # A subagent's hook input carries the parent's session_id plus agent_id
        # (fixtures/askuser/post-bash-in-subagent.json), so without the check it
        # would be handed the boss's restore when it compacts.
        self.install_shape("alpha")
        out = self.run_hook({"session_id": SID, "hook_event_name": "SessionStart",
                             "source": "compact", "agent_id": "a1",
                             "agent_type": "general-purpose"})
        self.assertEqual(out, "")

    def test_the_boss_itself_still_gets_the_restore(self):
        self.install_shape("alpha")
        out = self.run_hook({"session_id": SID, "hook_event_name": "SessionStart",
                             "source": "compact"})
        self.assertNotIn("agent_id", out)
        ctx = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("You are the /boss of track `alpha`, just compacted.", ctx)


if __name__ == "__main__":
    unittest.main()
