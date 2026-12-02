#!/usr/bin/env python3
"""Sentences SKILL.md must carry, and wordings it must not.

Run: python3 skills/boss/test_skill_text.py
"""
import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE / "SKILL.md"


def flat() -> str:
    return " ".join(SKILL.read_text().split())


class CodexUsageLimit(unittest.TestCase):
    """Ticket 12: a usage limit or an outage means the fallback review now, not a wait."""

    SENTENCE = ("On a usage limit or an outage, a plan's review is the labelled fallback review (Opus, "
                "read-only), run the same turn, with the reset time Codex gave in the review file's header; "
                "the review is never held for that time, and no wakeup or loop is scheduled for it.")

    def test_the_fallback_sentence_appears_exactly_once(self):
        self.assertEqual(flat().count(self.SENTENCE), 1)

    def test_it_sits_in_the_codex_routine(self):
        text = flat()
        start = text.index("Codex is the external reviewer, twice")
        self.assertLess(start, text.index(self.SENTENCE))
        self.assertLess(text.index(self.SENTENCE), text.index("How many rounds"))

    def test_the_fallback_is_posted_under_its_own_heading(self):
        text = flat()
        self.assertEqual(text.count('"Fallback review N (<model id>, Codex unavailable: <reason>; run by <name>)"'), 1)
        self.assertEqual(text.count('"Codex review N (run by <name>)" for a Codex answer'), 1)

    def test_a_pr_heads_fallback_is_never_run_by_hand_and_the_command_runs_it_with_a_track(self):
        """Ticket 06a: `boss_review.py --track T` runs the fallback itself, so the by-hand sentence is gone."""
        text = flat()
        self.assertNotIn("does not run that fallback from its command line yet", text)
        self.assertNotIn("so you run the Opus review by hand beside it", text)
        self.assertNotIn("ticket 06 makes it automatic and removes this sentence", text)
        self.assertEqual(text.count(self.NO_HAND), 1)
        self.assertLess(text.index(self.SENTENCE), text.index(self.NO_HAND))
        self.assertLess(text.index(self.NO_HAND), text.index("How many rounds"))

    def test_the_command_shown_for_a_pr_head_carries_the_track(self):
        self.assertEqual(flat().count("--author NAME --track T`."), 1)

    NO_HAND = ("A PR head's fallback review is never run by hand: with `--track T` the command runs it itself "
               "when Codex does not answer, lists the provisional GO in `pm/T.md` before it posts, and prints "
               "\"Fallback review N\"; without a usable track the PR waits for Codex, or for the owner's choice, "
               "when Codex does not answer (exit 4 or 7).")

    def test_no_line_tells_anyone_to_wait_for_the_reset(self):
        found = re.findall(r"\b(?:wait(?:s|ing)?|hold(?:s|ing)?|sleep(?:s|ing)?)\s+(?:for|until|till)\s+(?:the|its|a)?\s*"
                           r"(?:codex\s+)?(?:limit\s+)?reset", flat(), re.I)
        self.assertEqual(found, [])


class MergeRule(unittest.TestCase):
    """Ticket 08: one rule for every kind of GO, in place of the two absolute sentences."""

    RULE = ("The merge rule: a Codex GO on the head that merges may merge; a GO that is not Codex's (a "
            "provisional fallback review, or the owner's merge on tests alone) may merge only on a branch "
            "the repo marks non-deploying, which `boss_merge.py` decides; anything else does not merge, except a NO-GO "
            "through the gate's `--rounds-out`.")

    def test_the_old_absolute_sentences_are_gone(self):
        text = flat()
        self.assertNotIn("No PR merges without a GO on record", text)
        self.assertNotIn("every PR gets a Codex review on the head that merges", text)

    def test_the_new_rule_appears_exactly_once(self):
        self.assertEqual(flat().count(self.RULE), 1)

    def test_the_plan_half_and_the_message_only_line_stay(self):
        text = flat()
        self.assertEqual(text.count("No plan is dispatched from without a Codex GO."), 1)
        self.assertIn("no merge order is given on a GO that exists only in a message", text)

    def test_the_sentence_on_production_merges_follows_the_rule(self):
        self.assertIn("merges where nothing deploys, on a Codex GO or on a provisional fallback GO (the repo "
                      "marks the branch non-deploying)", flat())


class MergeGate(unittest.TestCase):
    """Ticket 11a: the skill names the merge command, its outcomes, and the three things the gate does not cover."""

    COMMAND = "python3 ${CLAUDE_PLUGIN_ROOT}/skills/boss/boss_merge.py --repo OWNER/REPO --pr N"
    OUTCOMES = ("Its exit codes: 0 merged, 3 and 4 refused, 5 failed or unverified (the merge or the check after it), "
                "7 a read failed.")
    REFUSAL = ("A refusal (3 or 4) is an instruction to get the right review, not to work around it.")
    LIMITS = (
        "A `gh pr merge` typed by hand in a worker's or the owner's own shell is outside the gate, and only branch "
        "protection on the repo closes that, which the plugin cannot set.",
        "A base retargeted between the check and the merge is detected after the fact (exit 5, `base-changed`) and "
        "not prevented.",
        "The gate trusts the repo's `.boss/deploy.json`, so a listed branch that later starts to deploy is outside "
        "what the gate can see.",
    )

    def section(self):
        """From the sentence that ends P14's merge paragraph to the next heading."""
        text = flat()
        start = text.index("no merge order is given on a GO that exists only in a message")
        return text[start:text.index("### P15", start)]

    def test_the_command_is_named_once_with_its_flags(self):
        sec = self.section()
        self.assertEqual(sec.count(self.COMMAND), 1)
        self.assertIn("`--dry-run`", sec)
        self.assertIn("`--test-only-since SHA`", sec)

    def test_the_outcomes_are_named(self):
        self.assertEqual(self.section().count(self.OUTCOMES), 1)

    def test_a_refusal_is_an_instruction_not_an_obstacle(self):
        self.assertEqual(self.section().count(self.REFUSAL), 1)

    def test_each_of_the_three_limits_is_one_plain_sentence(self):
        sec = self.section()
        for limit in self.LIMITS:
            with self.subTest(limit):
                self.assertEqual(sec.count(limit), 1)

    def test_the_hard_rule_is_named(self):
        self.assertEqual(self.section().count("`PR merge outside boss_merge`"), 1)


class RoundsOut(unittest.TestCase):
    """headless-workers 08: the boss merges a run-out PR through the gate, never by hand."""

    def test_the_boss_and_the_dispatch_name_the_flag_and_forbid_the_hand_merge(self):
        text = flat()
        self.assertIn("the boss merges through the gate, never with `gh pr merge`", text)
        self.assertIn("--rounds-out ROUND --sensitive yes|no --minor 1:c=TICKET.md", text)
        self.assertIn("> with your class (a to d): I merge through the gate with `--rounds-out`, or send it back. "
                      "> Neither of us runs `gh pr merge`.", text)
        self.assertIn("I merge it with the gate's `--rounds-out`, never `gh pr merge`", text)
        self.assertNotIn("unless an open finding is of class a. ", text)


class CodexDownChoice(unittest.TestCase):
    """Ticket 09b: the boss asks the owner once, records the answer, and does not ask twice."""

    def section(self):
        text = flat()
        start = text.index("**When a `Codex down` blocker is open, ask the owner once what to do**")
        return text[start:text.index("A plan is reviewed by hand", start)]

    def test_the_three_options_and_the_recommendation_first(self):
        sec = self.section()
        self.assertIn("recommendation first, three options: wait for Codex; accept the fallback review", sec)
        self.assertIn("or merge on tests alone (only where nothing deploys, only through `--waive`)", sec)

    def test_tests_alone_has_a_consent_of_its_own_asked_in_the_boss_own_turn(self):
        """Ticket 09c: the CONSENT: question, its exact button, the token, and `--waive` named once."""
        text = flat()
        self.assertEqual(text.count("**Merging on tests alone needs a consent of its own**"), 1)
        self.assertEqual(text.count("`CONSENT: merge PRs of <track> on tests alone while Codex is down (no review of any kind), "
                                    "only where nothing deploys? Command: <cmd>`"), 1)
        for part in ("not a choice", "ask once more in your own turn with `AskUserQuestion`, exactly one question",
                     "the first labelled exactly `Yes, merge on tests alone`", "a button, not free text",
                     "consent token", "any later `AskUserQuestion` withdraws it",
                     "codex_blocker.py --choose T tests-alone --test-cmd '<cmd>'", "On a no, record nothing",
                     "Both commands refuse without the token"):
            self.assertIn(part, text)
        self.assertEqual(text.count("boss_review.py --waive "), 1)
        import consent
        self.assertIn("`%s`" % consent.AFFIRMATIVE, text)

    def test_it_asks_by_card_and_never_in_prose(self):
        sec = self.section()
        self.assertIn("ask by card (`boss-ask`, the blocker's id written on its line first;", sec)
        self.assertNotIn("concierge", sec)

    def test_the_skill_spawns_no_concierge(self):
        text = flat()
        self.assertNotRegex(text, r"(?i)concierge")
        self.assertNotIn("references/concierge", text)
        steps = text[text.index("**Ask by card"):]
        self.assertNotIn("--concierge", steps)

    def test_the_hand_clear_sentence_carries_its_example_and_never_a_bare_cleared(self):
        sec = self.section()
        self.assertIn("`cleared=<ISO-8601 time with UTC offset>` on its line (for example "
                      "`cleared=2026-11-12T10:30+01:00`), do not delete it", sec)
        self.assertNotRegex(sec, r"cleared=(?![<2])")

    def test_the_commands_and_the_line_format_are_named(self):
        sec = self.section()
        for part in ("codex_blocker.py --choice T", "codex_blocker.py --choose T wait", "--choose T accept-fallback",
                     "- [codex-choice <blocker id>] <choice> - <ts>", "under `## Decisions in force`"):
            self.assertIn(part, sec)

    def test_a_no_answer_writes_nothing_and_the_question_is_never_a_boss_unask_kind(self):
        sec = self.section()
        self.assertIn("A `NO ANSWER` writes nothing and the blocker stays open", sec)
        self.assertIn("never recorded as a `boss-unask` kind", sec)

    def test_it_appears_once_and_the_merge_rule_still_names_the_tests_alone_case(self):
        text = flat()
        self.assertEqual(text.count("ask the owner once what to do"), 1)
        self.assertEqual(text.count(MergeRule.RULE), 1)
        self.assertIn("the owner's merge on tests alone", MergeRule.RULE)


class PulsePark(unittest.TestCase):
    """Pulse-park ticket 03: a park is a command and a checked event, never prose."""

    def test_the_command_the_three_local_events_and_the_two_hours_are_named(self):
        text = flat()
        self.assertIn("`boss-park <track> <worker> --until <event>`", text)
        for event in ("`ticket:<id>`", "`worker:<name>`", "`owner:<question id>`"):
            self.assertIn(event, text)
        self.assertIn("a clock time is not an event", text)
        self.assertIn("ends after 2 hours at most", text)

    def test_below_the_floor_the_longest_parked_worker_is_retired_first(self):
        """Pulse-park ticket 07."""
        text = flat()
        self.assertIn("retire the worker parked longest", text)
        self.assertIn("keeping its park recorded", text)
        self.assertIn("start nobody", text)


class ContentsSurvivesTheCompaction(unittest.TestCase):
    """compact-restore 02: after a compaction Claude Code re-attaches the skill as its first
    20,000 characters (`Base directory for this skill: <path>`, a blank line, the body without
    frontmatter). `## Contents` sits inside that and names every heading below it."""

    LIMIT = 20000
    # A plugin cache path longer than any real one, so a deeper install still fits.
    BASE = "Base directory for this skill: /" + "x" * 200 + "/skills/boss\n\n"

    def body(self):
        text = SKILL.read_text(encoding="utf-8")
        return re.sub(r"\A---\n.*?\n---\n+", "", text, count=1, flags=re.S)

    def contents(self, body):
        m = re.search(r"^## Contents\n(.*?)(?=^## )", body, re.M | re.S)
        self.assertIsNotNone(m, "no `## Contents` section")
        return m

    def test_contents_ends_inside_what_comes_back(self):
        body = self.body()
        m = self.contents(body)
        self.assertLessEqual(len(self.BASE) + m.end(), self.LIMIT)

    def test_contents_names_every_heading_verbatim(self):
        body = self.body()
        listed = self.contents(body).group(1)
        fence = False
        below = body[body.index("\n## Contents\n"):]
        for line in below.splitlines():
            if line.lstrip().startswith("```"):
                fence = not fence
            if fence or not re.match(r"^###? ", line) or line == "## Contents":
                continue
            with self.subTest(heading=line):
                self.assertIn("`%s`" % line, listed)

    def test_every_listed_heading_exists(self):
        body = self.body()
        listed = re.findall(r"^- `(#{2,3} [^`]+)`:", self.contents(body).group(1), re.M)
        headings = set(re.findall(r"^#{2,3} .*$", body, re.M))
        for h in listed:
            with self.subTest(heading=h):
                self.assertIn(h, headings)


class BackgroundWorkers(unittest.TestCase):
    """Ticket 05: the skills carry the background worker (`spawn --bg`) next to the pane worker."""

    TEAM = HERE.parent / "team" / "SKILL.md"

    def test_the_carrier_table_has_a_background_worker_row(self):
        text = flat()
        table = text[text.rindex("## Carriers"):text.rindex("## Never defer")]
        self.assertIn("**Background worker** (`spawn`, the default)", table)
        self.assertIn("**Worker** in its own pane (`spawn --pane`)", table)

    def test_the_skill_says_bg_is_the_default_and_when_to_give_pane(self):
        text = flat()
        self.assertIn("`spawn` starts a background worker unless you give `--pane`", text)
        self.assertIn("the owner wants to watch or steer", text)
        lifecycle = SKILL.read_text()
        lifecycle = lifecycle[lifecycle.rindex("### Lifecycle"):lifecycle.rindex("**Ownership")]
        self.assertIn("spawn <dir> [name] --pane", lifecycle)

    def test_the_lifecycle_lists_every_background_command(self):
        text = SKILL.read_text()
        block = text[text.rindex("### Lifecycle"):text.rindex("**Ownership")]
        for cmd in ("spawn <dir> [name] [--brief F]", "retire bg:<jobId>", "restart bg:<jobId>",
                    "attach <bg:jobId|name>", "who <from>"):
            self.assertIn(cmd, block)

    def test_one_section_says_how_a_background_worker_differs(self):
        text = flat()
        section = text[text.rindex("### Background workers"):text.rindex("**Ownership")]
        for must in ("claude attach <jobId>", "`from`", "never the `from-name`", "pm/<track>.bg-workers",
                     "Workspace not trusted", "`list --mine`", "`bg:<jobId>`"):
            self.assertIn(must, section)
        self.assertEqual(SKILL.read_text().count("\n### Background workers\n"), 1)

    def test_a_blocker_on_a_background_worker_names_the_attach_command(self):
        text = flat()
        self.assertIn("Name the pane, or for a background worker `claude attach <jobId>`", text)

    def test_the_ladder_names_the_attach_command_for_a_background_worker(self):
        ladder = " ".join((HERE / "references" / "escalation.md").read_text().split())
        self.assertEqual(ladder.count("`claude attach <jobId>`"), 2)
        self.assertIn("the pane (or the attach command)", ladder)

    def test_the_team_skill_places_a_sender_by_from(self):
        text = " ".join(self.TEAM.read_text().split())
        self.assertIn("`from-name` can be a title Claude Code made up", text)
        self.assertIn("boss-lifecycle.sh who <from>", text)


class HandoffName(unittest.TestCase):
    """Ticket 30: a name freed earlier today can come back, so a handoff name carries the ticket
    and never lands on a file that already exists."""

    def test_the_dispatch_names_worker_date_and_ticket(self):
        text = flat()
        self.assertIn("write `handoff-<name>-<date>-<N>.md` in your cwd", text)
        self.assertNotIn("`handoff-<name>-<date>.md`", text)

    def test_it_never_overwrites_an_existing_file(self):
        self.assertIn("if that file already exists, tracked or not, never write over it: use the first free of `-b`, `-c`, `-d` and so on, after `<N>`, as in `handoff-Otilia-2026-12-02-30-b.md`", flat())


if __name__ == "__main__":
    unittest.main()
