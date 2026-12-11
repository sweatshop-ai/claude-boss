#!/usr/bin/env python3
"""Tests for frontier.py — which tickets a boss may hand out now.

Run: python3 skills/hand-to-boss/test_frontier.py

Tickets are the local-file format to-tickets writes: one `NN-slug.md` per
ticket, a `**Blocked by:**` field either inline or as a bullet list, a
`**Status:**` line, and optionally a `**Claimed by:**` line.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

FRONTIER = Path(__file__).resolve().parent / "frontier.py"


def ticket(num, title, blocked, status="ready-for-agent", claimed=None):
    lines = ["# %s: %s" % (num, title), "", "**What to build:** something.", ""]
    if blocked is not None:
        lines += ["**Blocked by:** " + blocked, ""]
    if claimed:
        lines += ["**Claimed by:** " + claimed, ""]
    lines += ["**Status:** " + status, "", "- [ ] it works", ""]
    return "\n".join(lines)


class FrontierCase(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="frontier-test-"))

    def tearDown(self):
        shutil.rmtree(self.dir)

    def put(self, name, text):
        (self.dir / name).write_text(text)

    def run_json(self):
        r = subprocess.run([sys.executable, str(FRONTIER), "--json", str(self.dir)],
                           capture_output=True, text=True)
        return r.returncode, (json.loads(r.stdout) if r.stdout.strip() else None), r.stderr

    def by_num(self, out):
        return {t["num"]: t for t in out["tickets"]}

    def test_no_blockers_is_ready(self):
        self.put("01-a.md", ticket("01", "A", "None (can start immediately)"))
        code, out, _ = self.run_json()
        self.assertEqual(code, 0)
        self.assertEqual(out["ready"], ["01"])

    def test_bullet_blockers_internal_and_external(self):
        self.put("01-a.md", ticket("01", "A", "None (can start immediately)"))
        self.put("02-b.md", ticket("02", "B",
                                   "\n- 01: A\n- External: staging copy exists (ops team)"))
        self.put("03-c.md", ticket("03", "C", "\n- 01: A"))
        code, out, _ = self.run_json()
        self.assertEqual(code, 0)
        t = self.by_num(out)
        self.assertEqual(t["02"]["blocked_by"], ["01"])
        self.assertEqual([e["what"] for e in t["02"]["external"]], ["staging copy exists (ops team)"])
        self.assertEqual(t["02"]["state"], "waiting")
        self.assertEqual(t["03"]["state"], "waiting")
        self.assertEqual(out["ready"], ["01"])

    def test_done_blocker_opens_the_next(self):
        self.put("01-a.md", ticket("01", "A", "None", status="done"))
        self.put("02-b.md", ticket("02", "B", "01"))
        code, out, _ = self.run_json()
        self.assertEqual(out["ready"], ["02"])
        self.assertEqual(self.by_num(out)["01"]["state"], "done")

    def test_external_only_is_not_ready(self):
        self.put("01-a.md", ticket("01", "A", "\n- External: billing linked (finance)"))
        code, out, _ = self.run_json()
        self.assertEqual(out["ready"], [])
        self.assertEqual([(e["num"], e["what"]) for e in out["external"]], [("01", "billing linked (finance)")])

    def test_claimed_is_not_ready(self):
        self.put("01-a.md", ticket("01", "A", "None", status="in-progress", claimed="Mei 2026-09-29 10:00"))
        code, out, _ = self.run_json()
        self.assertEqual(out["ready"], [])
        self.assertEqual(self.by_num(out)["01"]["state"], "claimed")
        self.assertEqual(self.by_num(out)["01"]["claimed_by"], "Mei 2026-09-29 10:00")

    def test_placeholder_claimant_counts_as_unclaimed(self):
        for i, word in enumerate(["none", "None", "NOBODY", "nobody", "unclaimed", "Unclaimed", "-", ""], 1):
            self.put("%02d-t.md" % i, ticket("%02d" % i, "T", "None", claimed=word or None) if word
                     else ticket("%02d" % i, "T", "None").replace("**Status:**", "**Claimed by:**\n\n**Status:**"))
        code, out, _ = self.run_json()
        self.assertEqual(out["ready"], ["%02d" % i for i in range(1, 9)])
        for t in out["tickets"]:
            self.assertEqual(t["state"], "ready")
            self.assertEqual(t["claimed_by"], "")

    def test_claim_takes_a_placeholder_and_replaces_the_line(self):
        self.put("01-a.md", ticket("01", "A", "None", claimed="none"))
        r = self.claim("1", "Mei")
        self.assertEqual(r.returncode, 0, r.stderr)
        text = (self.dir / "01-a.md").read_text()
        self.assertEqual(text.lower().count("claimed by"), 1)
        self.assertRegex(text, r"\*\*Claimed by:\*\* Mei \d{4}-\d\d-\d\d \d\d:\d\d\n\n\*\*Status:\*\* in-progress")
        self.assertEqual(self.claim("1", "Ada").returncode, 3)

    def test_claim_with_two_claimed_by_lines_leaves_one_and_blocks_a_second_claim(self):
        text = ticket("01", "A", "None").replace("**Status:**", "**Claimed by:**\n\n**Claimed by:** none\n\n**Status:**")
        self.put("01-a.md", text)
        self.assertEqual(self.claim("1", "Ann").returncode, 0)
        self.assertEqual((self.dir / "01-a.md").read_text().lower().count("claimed by"), 1)
        self.assertEqual(self.claim("1", "Bob").returncode, 3)

    def test_a_real_claimant_beats_a_placeholder_in_either_order(self):
        before = ticket("01", "A", "None").replace(
            "**Status:**", "**Claimed by:** Ann 2026-11-05 10:00\n\n**Claimed by:** none\n\n**Status:**")
        after = ticket("02", "B", "None", claimed="Ann 2026-11-05 10:00") + "\n**Claimed by:** nobody\n"
        empty = ticket("03", "C", "None", claimed="Ann 2026-11-05 10:00") + "\n**Claimed by:**\n"
        self.put("01-a.md", before)
        self.put("02-b.md", after)
        self.put("03-c.md", empty)
        code, out, _ = self.run_json()
        for n in ("01", "02", "03"):
            self.assertEqual(self.by_num(out)[n]["state"], "claimed")
            self.assertEqual(self.claim(n, "Bob").returncode, 3)

    def test_a_name_that_starts_with_a_placeholder_word_is_a_claimant(self):
        self.put("01-a.md", ticket("01", "A", "None", claimed="Nobody-Special 2026-11-05 10:00"))
        code, out, _ = self.run_json()
        self.assertEqual(self.by_num(out)["01"]["state"], "claimed")

    def test_missing_blocked_by_fails_the_input_check(self):
        self.put("01-a.md", ticket("01", "A", None))
        code, out, err = self.run_json()
        self.assertEqual(code, 2)
        self.assertIn("01-a.md", err)
        self.assertIn("Blocked by", err)

    def test_no_tickets_fails_the_input_check(self):
        code, out, err = self.run_json()
        self.assertEqual(code, 2)
        self.assertIn("no ticket files", err)

    def test_unknown_reference_is_reported(self):
        self.put("01-a.md", ticket("01", "A", "\n- 07: does not exist"))
        code, out, err = self.run_json()
        self.assertEqual(code, 2)
        self.assertIn("07", err)

    def test_numbers_inside_external_text_are_not_blockers(self):
        self.put("01-a.md", ticket("01", "A", "None"))
        self.put("02-b.md", ticket("02", "B", "\n- External: asked on 2026-09-29, ticket 01 of theirs"))
        code, out, _ = self.run_json()
        self.assertEqual(self.by_num(out)["02"]["blocked_by"], [])

    def test_text_output_names_the_frontier(self):
        self.put("01-a.md", ticket("01", "A", "None"))
        self.put("02-b.md", ticket("02", "B", "\n- External: key from the owner"))
        r = subprocess.run([sys.executable, str(FRONTIER), str(self.dir)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertIn("Ready now: 01", r.stdout)
        self.assertIn("02: key from the owner", r.stdout)

    # -- graph validation (review item 2)

    def test_self_block_fails(self):
        self.put("01-a.md", ticket("01", "A", "\n- 01: A"))
        code, out, err = self.run_json()
        self.assertEqual(code, 2)
        self.assertIn("blocks itself", err)

    def test_cycle_fails(self):
        self.put("01-a.md", ticket("01", "A", "\n- 03: C"))
        self.put("02-b.md", ticket("02", "B", "\n- 01: A"))
        self.put("03-c.md", ticket("03", "C", "\n- 02: B"))
        code, out, err = self.run_json()
        self.assertEqual(code, 2)
        self.assertIn("cycle", err)
        self.assertIn("01", err)

    def test_non_utf8_ticket_is_a_clean_error(self):
        (self.dir / "01-a.md").write_bytes(b"# 01: A\n\n**Blocked by:** None\n\xff\xfe\n")
        code, out, err = self.run_json()
        self.assertEqual(code, 2)
        self.assertIn("01-a.md", err)
        self.assertNotIn("Traceback", err)

    # -- only the leading id of a blocker counts (review item 3)

    def test_numbers_in_a_blocker_title_are_not_blockers(self):
        self.put("01-a.md", ticket("01", "A", "None"))
        self.put("10-j.md", ticket("10", "J", "None"))
        self.put("11-k.md", ticket("11", "K", "\n- 01: Top 10 pages, 3 languages"))
        code, out, _ = self.run_json()
        self.assertEqual(code, 0)
        self.assertEqual(self.by_num(out)["11"]["blocked_by"], ["01"])

    # -- status matches on its leading word (review item 4)

    def test_status_done_with_a_date_is_done(self):
        self.put("01-a.md", ticket("01", "A", "None", status="done (2026-09-30)"))
        self.put("02-b.md", ticket("02", "B", "\n- 01: A"))
        self.put("03-c.md", ticket("03", "C", "None", status="**Done** - verified"))
        code, out, _ = self.run_json()
        t = self.by_num(out)
        self.assertEqual(t["01"]["state"], "done")
        self.assertEqual(t["03"]["state"], "done")
        self.assertEqual(out["ready"], ["02"])

    def test_a_resolved_decision_ticket_is_done(self):
        # wayfinder writes `Status: resolved` on its decision tickets
        self.put("01-a.md", ticket("01", "A", "None", status="resolved"))
        self.put("02-b.md", ticket("02", "B", "None", status="**Resolved** (decision)"))
        self.put("03-c.md", ticket("03", "C", "\n- 01: A\n- 02: B"))
        self.put("04-d.md", ticket("04", "D", "None", status="unresolved"))
        code, out, _ = self.run_json()
        t = self.by_num(out)
        self.assertEqual((t["01"]["state"], t["02"]["state"]), ("done", "done"))
        self.assertEqual(out["ready"], ["03", "04"])

    # -- what tiroir-work reads: party, person, path, last_update

    def fields(self, num, extra):
        return ticket(num, "T", "None").replace("**Status:**", extra + "\n\n**Status:**")

    def test_party_and_person_are_read_or_defaulted(self):
        self.put("01-a.md", self.fields("01", "**Party:** owner\n\n**Person:** Ann Example"))
        self.put("02-b.md", ticket("02", "B", "None"))
        self.put("03-c.md", ticket("03", "C", "None", status="in-progress", claimed="Mei 2026-09-29 10:00"))
        self.put("04-d.md", ticket("04", "D", "None", status="waiting"))
        code, out, err = self.run_json()
        self.assertEqual(code, 0, err)
        t = self.by_num(out)
        self.assertEqual([t[n]["party"] for n in ("01", "02", "03", "04")], ["owner", "agent", "agent", None])
        self.assertEqual([t["01"]["person"], t["02"]["person"]], ["Ann Example", None])

    def test_a_human_ticket_is_not_ready_for_agents(self):
        self.put("01-a.md", ticket("01", "A", "None", status="ready-for-human"))
        self.put("02-b.md", self.fields("02", "**Party:** client-a"))
        self.put("03-c.md", self.fields("03", "**Party:** Agent"))
        self.put("04-d.md", ticket("04", "D", "01", status="ready-for-human"))
        code, out, err = self.run_json()
        self.assertEqual(code, 0, err)
        t = self.by_num(out)
        self.assertEqual([t[n]["state"] for n in ("01", "02", "03", "04")],
                         ["for-human", "for-human", "ready", "waiting"])
        self.assertIsNone(t["01"]["party"])
        self.assertEqual(out["ready"], ["03"])
        r = self.claim("01", "Mei")
        self.assertEqual(r.returncode, 3)
        self.assertIn("for a person", r.stderr)
        text = subprocess.run([sys.executable, str(FRONTIER), str(self.dir)],
                              capture_output=True, text=True).stdout
        self.assertIn("On a person: 01, 02 (client-a)", text)

    def git(self, *args, **env):
        subprocess.run(["git", "-C", str(self.dir), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                        "-c", "commit.gpgsign=false"] + list(args),
                       check=True, capture_output=True, env=dict(os.environ, **env))

    def test_path_and_last_update_from_the_last_commit_else_mtime(self):
        self.put("01-a.md", ticket("01", "A", "None"))
        self.git("init", "-q")
        self.git("add", "01-a.md")
        self.git("commit", "-qm", "one", GIT_COMMITTER_DATE="2026-03-04T12:00:00+00:00")
        self.put("02-b.md", ticket("02", "B", "None"))
        when = time.mktime((2026, 5, 6, 12, 0, 0, 0, 0, -1))
        for name in ("01-a.md", "02-b.md"):
            os.utime(self.dir / name, (when, when))
        code, out, err = self.run_json()
        self.assertEqual(code, 0, err)
        t = self.by_num(out)
        self.assertEqual(t["01"]["path"], str((self.dir / "01-a.md").resolve()))
        self.assertEqual([t["01"]["last_update"], t["02"]["last_update"]], ["2026-03-04", "2026-05-06"])

    # -- external blockers are objects

    def test_an_external_closed_without_a_date_stays_open(self):
        self.put("01-a.md", ticket("01", "A", "\n- External: reopen the account (closed)"))
        code, out, err = self.run_json()
        self.assertEqual(code, 0, err)
        self.assertEqual([e["closed"] for e in self.by_num(out)["01"]["external"]], [False])

    def test_external_blockers_have_an_id_a_party_and_a_closed_state(self):
        self.put("01-a.md", ticket("01", "A", "\n- External: a signed order (client-a)\n"
                                   "- External q7: client-b: the access list"))
        self.put("02-b.md", ticket("02", "B", "\n- External q8: client-b: the key (closed 2026-12-01)"))
        code, out, err = self.run_json()
        self.assertEqual(code, 0, err)
        t = self.by_num(out)
        self.assertEqual(t["01"]["external"], [
            {"id": "01/x1", "party": None, "what": "a signed order (client-a)", "closed": False},
            {"id": "q7", "party": "client-b", "what": "the access list", "closed": False}])
        self.assertEqual(t["02"]["external"], [
            {"id": "q8", "party": "client-b", "what": "the key", "closed": True}])
        self.assertEqual(out["ready"], ["02"])
        self.assertEqual([e["id"] for e in out["external"]], ["01/x1", "q7"])

    # -- prose the parser cannot read is reported, never dropped (research cases, anonymised)

    def tickets_for_prose(self):
        for n in ("02", "04", "18", "19", "20"):
            self.put("%s-t.md" % n, ticket(n, "T", "None (can start immediately)."))

    def test_inline_prose_is_reported_with_file_and_line(self):
        self.tickets_for_prose()
        cases = {
            "21": "02 sent, plus its default date passed. The owner's OK for the write, asked once.",
            "22": "04. A yes from client-a (silence is not a yes). The owner's OK.",
            "23": "18, 19, 20. The owner approves the final text; they send it, no agent sends mail.",
            "24": "None (can start immediately). Owner: the owner, in the meeting.",
            "25": "None. The owner's 2FA login on the back office.",
            "26": "External: a call with client-a; client-b's sign-off",
        }
        for n, blocked in cases.items():
            self.put("%s-t.md" % n, ticket(n, "T", blocked))
        code, out, err = self.run_json()
        self.assertEqual(code, 2)
        self.assertIsNone(out)
        for n in cases:
            self.assertIn("%s-t.md:5: cannot read" % n, err)
        self.assertIn("client-b's sign-off", err)
        self.assertEqual(self.claim("18", "Mei").returncode, 2)

    def test_a_bullet_that_is_neither_id_nor_external_is_reported(self):
        self.put("01-a.md", ticket("01", "A", "\n- the owner's sign-off"))
        code, _, err = self.run_json()
        self.assertEqual(code, 2)
        self.assertIn("01-a.md:6", err)

    def test_the_inline_forms_that_are_read(self):
        for n in ("01", "02", "03"):
            self.put("%s-t.md" % n, ticket(n, "T", "None - can start immediately"))
        cases = {"04": "01, 02", "05": "01 and 02", "06": "01, 02, and 03",
                 "07": "01 (the writer; merged and live)", "11": "01 (decision 5: steps 3 and 4 first; same file)", "08": "02: Top pages", "09": "03.",
                 "10": "External: a review of #1 and #2"}
        for n, blocked in cases.items():
            self.put("%s-t.md" % n, ticket(n, "T", blocked))
        code, out, err = self.run_json()
        self.assertEqual(code, 0, err)
        t = self.by_num(out)
        self.assertEqual([t[n]["blocked_by"] for n in sorted(cases)],
                         [["01", "02"], ["01", "02"], ["01", "02", "03"], ["01"], ["02"], ["03"], [], ["01"]])

    def test_a_checklist_after_the_field_is_not_a_blocker(self):
        self.put("01-a.md", ticket("01", "A", "None (can start immediately)\n\n- [x] done\n- [ ] open"))
        self.put("02-b.md", ticket("02", "B", "\n- 01\n\n- [ ] it works"))
        self.put("03-c.md", ticket("03", "C", "nothing"))
        code, out, err = self.run_json()
        self.assertEqual(code, 0, err)
        self.assertEqual([t["blocked_by"] for t in out["tickets"]], [[], ["01"], []])

    def test_a_checklist_that_is_the_whole_field_is_reported(self):
        self.put("01-a.md", ticket("01", "A", "\n- [ ] the sign-off"))
        code, _, err = self.run_json()
        self.assertEqual(code, 2)
        self.assertIn("01-a.md:6", err)

    def test_a_comma_in_inline_external_text_stays_in_the_item(self):
        self.put("01-a.md", ticket("01", "A", "None"))
        self.put("02-b.md", ticket("02", "B", "External q6: owner: the change, outside this track, later, 01"))
        code, out, err = self.run_json()
        self.assertEqual(code, 0, err)
        t = self.by_num(out)["02"]
        self.assertEqual(t["blocked_by"], ["01"])
        self.assertEqual([e["what"] for e in t["external"]], ["the change, outside this track, later"])

    def blockers_of(self, blocked):
        for n in ("01", "02"):
            self.put("%s-t.md" % n, ticket(n, "T", "None"))
        self.put("09-t.md", ticket("09", "T", blocked))
        code, out, err = self.run_json()
        return code, (self.by_num(out)["09"] if out else None), err

    def test_prose_after_a_parenthesis_is_not_swallowed(self):
        code, _, err = self.blockers_of("01 (merged) and owner sign-off (pending)")
        self.assertEqual(code, 2, err)

    def assert_unread(self, blocked, *lines):
        """The ticket body's `lines` (file line numbers) are reported and the folder exits 2."""
        code, _, err = self.blockers_of(blocked)
        self.assertEqual(code, 2, "%r was read: %s" % (blocked, err))
        for line in lines:
            self.assertIn("09-t.md:%d:" % line, err, blocked)

    def test_a_blocker_after_the_checklist_is_reported(self):
        self.assert_unread("\n- 01\n- [x] draft prepared\n- External: legal approval\n- 02", 8, 9)
        for tail in ("- #2 finish the rollout", "- 2a finish the rollout", "- 02 finish the rollout",
                     "**x** and 02", "* 02", "1. 02"):
            self.assert_unread("\n- 01\n- [x] done\n" + tail, 8)

    def test_indented_lines_under_a_checklist_item_are_part_of_it(self):
        code, t, err = self.blockers_of("\n- 01\n- [ ] tell the channels\n  - #engineering\n\n  and more")
        self.assertEqual(code, 0, err)
        self.assertEqual(t["blocked_by"], ["01"])

    def test_a_fence_comment_quote_or_table_in_the_field_is_reported(self):
        for hide in ("```", "~~~", "<!-- sheaf-comment quote=\"q1\"", "> 02", "| 02 |", "-->"):
            self.assert_unread("\n- 01\n\n%s\n- 02" % hide, 8)

    def test_prose_after_the_field_is_reported(self):
        self.assert_unread("01\n\nAlso waits on the legal sign-off.", 7)
        self.assert_unread("\n- 01\n\nNote: also these:\n\n- External: legal approval", 8)

    def test_an_indented_heading_ends_the_field(self):
        code, t, err = self.blockers_of("None\n\n  ## Acceptance criteria\n\n- anything")
        self.assertEqual(code, 0, err)
        self.assertEqual(t["blocked_by"], [])

    def test_a_second_blocked_by_field_is_reported(self):
        self.assert_unread("01\n\n**Blocked by:** None", 7)

    def test_an_empty_field_is_reported(self):
        self.assert_unread("\n", 5)

    def test_words_after_the_id_are_reported(self):
        for item in ("- 01 plus legal approval", "- 01 - 02", "- 01 \u2013 02", "- 01 & 02"):
            self.assert_unread("\n" + item, 6)
        self.assert_unread("01 (see, 02", 5)
        self.assert_unread("01: a (x, 02", 5)
        self.assert_unread("01) , 02", 5)

    def test_a_bullet_after_a_wrapped_bullet_is_still_read(self):
        code, _, err = self.blockers_of("\n- 01\n  more words\n- External: legal approval")
        self.assertEqual(code, 2)
        self.assertIn("more words", err)

    def test_an_indented_field_after_the_checklist_is_still_a_field(self):
        code, t, err = self.blockers_of("\n- 01\n- [ ] item\n  **Party:** human")
        self.assertEqual(code, 0, err)
        self.assertEqual(t["party"], "human")

    def test_a_blank_line_does_not_end_the_blocker_list(self):
        code, _, err = self.blockers_of("\n- 01\n\n  more words\n- External: legal approval")
        self.assertEqual(code, 2)
        self.assertIn("more words", err)
        code, t, err = self.blockers_of("\n- 01\n\n\n- 02")
        self.assertEqual(t["blocked_by"], ["01", "02"], err)

    def test_a_markdown_link_to_a_pr_is_no_ticket_reference(self):
        self.put("12-t.md", ticket("12", "T", "None"))
        self.put("track.md", "## Open blockers\n\n- PR [#12](https://example.test/o/r/pull/12) awaits review\n")
        r = subprocess.run([sys.executable, str(FRONTIER), "--tracker", str(self.dir / "track.md"), str(self.dir)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2, r.stderr)

    def test_a_wrapped_line_starting_with_a_hash_number_is_reported(self):
        code, _, err = self.blockers_of("01\n#02")
        self.assertEqual(code, 2, err)

    def test_every_and_between_ids_splits(self):
        self.put("03-t.md", ticket("03", "T", "None"))
        code, t, err = self.blockers_of("01: deploy and 02 and 03")
        self.assertEqual(code, 0, err)
        self.assertEqual(t["blocked_by"], ["01", "02", "03"])

    def test_a_version_number_after_and_stays_in_the_title(self):
        code, t, err = self.blockers_of("02: support versions 1.0 and 2.0")
        self.assertEqual(code, 0, err)
        self.assertEqual(t["blocked_by"], ["02"])

    def test_a_pr_url_is_no_ticket_reference(self):
        self.put("12-t.md", ticket("12", "T", "None"))
        self.put("track.md", "## Open blockers\n\n- PR https://example.test/o/r/pull/12 awaits review\n")
        r = subprocess.run([sys.executable, str(FRONTIER), "--tracker", str(self.dir / "track.md"), str(self.dir)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2, r.stderr)

    def test_a_wrapped_blocked_by_line_is_reported(self):
        code, _, err = self.blockers_of("None\nThe owner's 2FA login.")
        self.assertEqual(code, 2)
        self.assertIn("09-t.md:6", err)

    def test_and_before_a_word_with_a_digit_stays_in_the_title(self):
        code, t, err = self.blockers_of("02: support OAuth and 2FA")
        self.assertEqual(code, 0, err)
        self.assertEqual(t["blocked_by"], ["02"])

    def test_a_comma_before_a_number_stays_in_the_external_text(self):
        code, t, err = self.blockers_of("External q3: owner: approve the order, 2 signatures required")
        self.assertEqual(code, 0, err)
        self.assertEqual((t["blocked_by"], t["external"][0]["what"]),
                         ([], "approve the order, 2 signatures required"))

    def test_an_external_id_without_a_digit_keeps_id_and_party(self):
        code, t, err = self.blockers_of("External legal: owner: sign the order")
        self.assertEqual(code, 0, err)
        self.assertEqual((t["external"][0]["id"], t["external"][0]["party"]), ("legal", "owner"))

    # -- the tracker's open blocker lines point at a ticket or a q id

    def run_tracker(self, body):
        self.put("track.md", body)
        return subprocess.run([sys.executable, str(FRONTIER), "--json", "--tracker",
                               str(self.dir / "track.md"), str(self.dir)], capture_output=True, text=True)

    def test_blocker_lines_naming_a_ticket_or_a_q_id_pass(self):
        for n in ("01", "02", "07"):
            self.put("%s-t.md" % n, ticket(n, "T", "None"))
        r = self.run_tracker(
            "## Open blockers\n\n- 01: ask client-a\n- [q6] 2026-11-25 17:45: access\n"
            "- 2026-12-11 q20 owner go\n* #7 waits on 01\n- ticket 02 waits\n"
            "- **02** go [ladder id=abcd t0=2026-09-18T10:53+02:00 last=0 next=2026-09-18T10:58+02:00 ask=\"go\"]\n"
            "- old line [ladder id=efgh cleared=2026-09-18T10:53+02:00 ask=\"x\"]\n- none\n"
            "  - a note under a line\n\n  and its second paragraph\n\n## Pending\n\nPlain text.\n")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_a_reference_that_does_not_open_the_line_is_not_one(self):
        self.put("12-t.md", ticket("12", "T", "None"))
        for line in ("- PR [dependabot[bot] #12](https://example.test/a/r/pull/12)",
                     "- [PR #12](https://example.test/a/r/pull/12)",
                     "- see https://github.com/acme/q3/pull/12",
                     "- approval <!-- sheaf-comment quote=\"q17\" -->",
                     "- q3 go <!-- sheaf-comment -->",
                     "- the release for feature/12", "- 12 signatures required",
                     "Plain text.", "  indented with no bullet above", "### q3", "```", "| q3 |"):
            r = self.run_tracker("## Open blockers\n\n%s\n" % line)
            self.assertEqual(r.returncode, 2, line)
            self.assertIn("track.md:3:", r.stderr, line)

    def test_nothing_under_the_heading_is_hidden(self):
        self.put("01-t.md", ticket("01", "T", "None"))
        for hide in ("```\n<!-- sheaf-comment\n```", "<!-- sheaf-comment\n## Roster\n-->", "````\n```\n````"):
            r = self.run_tracker("## Open blockers\n\n%s\n- ask the owner\n<!-- sheaf-comment b -->\n" % hide)
            self.assertIn("ask the owner", r.stderr, hide)

    def test_a_misspelled_blockers_heading_is_reported(self):
        self.put("01-t.md", ticket("01", "T", "None"))
        for head in ("## Open Blockers", "### Open blockers"):
            r = self.run_tracker("%s\n\n- ask the owner\n" % head)
            self.assertEqual(r.returncode, 2, head)
            self.assertIn("track.md:1:", r.stderr)

    def test_a_pr_number_or_an_empty_cleared_is_no_reference(self):
        self.put("12-t.md", ticket("12", "T", "None"))
        r = self.run_tracker("## Open blockers\n\n- PR #12 awaits review\n"
                             "- ask again [ladder id=abcd cleared= ask=\"x\"]\n+ plus bullet\n")
        self.assertEqual(r.returncode, 2, r.stderr)
        for line in (3, 4, 5):
            self.assertIn("track.md:%d:" % line, r.stderr)

    def test_a_line_naming_neither_is_reported_under_every_heading(self):
        self.put("01-t.md", ticket("01", "T", "None"))
        r = self.run_tracker(
            "## Open blockers\n\n- STATE AT WRAP-UP 2026-11-20 12:18: no open PR\n\n"
            "## Roster\n\n- Mei\n\n## Open blockers (second)\n\n- 01: go\n- ask client-a (99)\n"
            "- PR #500 waits for the owner\n")
        self.assertEqual(r.returncode, 2)
        self.assertIn("track.md:3:", r.stderr)
        self.assertIn("track.md:12:", r.stderr)
        self.assertIn("track.md:13:", r.stderr)
        self.assertNotIn("track.md:7:", r.stderr)
        self.assertNotIn("track.md:11:", r.stderr)

    def test_the_wrap_up_state_line_the_boss_skill_writes_is_read(self):
        skill = (FRONTIER.parent.parent / "boss" / "SKILL.md").read_text(encoding="utf-8")
        form = re.search(r"`(- STATE LINE [^`]*)`", skill).group(1)
        line = form.replace("<YYYY-MM-DD HH:MM>", "2026-11-20 12:18").replace("<your name>", "Mei")
        self.put("01-t.md", ticket("01", "T", "None"))
        r = self.run_tracker("## Open blockers\n\n%s\n" % line)
        self.assertEqual(r.returncode, 0, r.stderr)
        for other in ("- STATE LINE: waiting on the client", "- STATE 2026-11-20 no open PR",
                      "- the STATE LINE 2026-11-20", "- state line 2026-11-20 x", "STATE LINE 2026-11-20 x",
                      "- STATE LINE 2026-11-20 waiting on the client", "- STATE LINE 2026-11-20 12:18 (Mei) go",
                      "- STATE LINE 2026-11-20 (Mei): go",
                      "* STATE LINE 2026-11-20 12:18 (Mei): go", "-   STATE LINE 2026-11-20 12:18 (Mei): go",
                      '- STATE LINE 2026-11-20 12:18 (Mei): [ladder id=abcd ask="go"]'):
            r = self.run_tracker("## Open blockers\n\n%s\n" % other)
            self.assertEqual(r.returncode, 2, other)

    def test_the_state_line_takes_no_continuation_and_may_link_a_ladder_file(self):
        self.put("01-t.md", ticket("01", "T", "None"))
        state = "## Open blockers\n\n- STATE LINE 2026-11-20 12:18 (Mei): %s\n"
        r = self.run_tracker(state % "see [ladder-fix](brief.md)")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.run_tracker(state % "all done" + '  [ladder id=abcd ask="go"]\n')
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("track.md:4:", r.stderr)

    # -- the claim is written once, and a second claim is refused (review item 6)

    def claim(self, num, name):
        return subprocess.run([sys.executable, str(FRONTIER), "claim", str(self.dir), num, name],
                              capture_output=True, text=True)

    def test_claim_writes_the_line_and_takes_it_off_the_frontier(self):
        self.put("01-a.md", ticket("01", "A", "None"))
        r = self.claim("1", "Mei")
        self.assertEqual(r.returncode, 0, r.stderr)
        text = (self.dir / "01-a.md").read_text()
        self.assertRegex(text, r"\*\*Claimed by:\*\* Mei \d{4}-\d\d-\d\d \d\d:\d\d\n\n\*\*Status:\*\* in-progress")
        code, out, _ = self.run_json()
        self.assertEqual(out["ready"], [])
        self.assertEqual(self.by_num(out)["01"]["state"], "claimed")

    def test_second_claim_is_refused_and_leaves_the_file_alone(self):
        self.put("01-a.md", ticket("01", "A", "None"))
        self.assertEqual(self.claim("01", "Mei").returncode, 0)
        before = (self.dir / "01-a.md").read_text()
        r = self.claim("01", "Anselm")
        self.assertEqual(r.returncode, 3)
        self.assertIn("Mei", r.stderr)
        self.assertEqual((self.dir / "01-a.md").read_text(), before)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["01-a.md"])

    def test_claim_refuses_a_ticket_that_is_not_ready(self):
        self.put("01-a.md", ticket("01", "A", "None"))
        self.put("02-b.md", ticket("02", "B", "\n- 01: A"))
        r = self.claim("02", "Mei")
        self.assertEqual(r.returncode, 3)
        self.assertIn("not ready", r.stderr)

    # -- one id form everywhere (review item 7)

    def test_ids_are_normalised_once(self):
        self.put("1-a.md", ticket("1", "A", "None", status="done"))
        self.put("2-b.md", ticket("2", "B", "\n- 1: A"))
        code, out, _ = self.run_json()
        self.assertEqual(code, 0)
        t = self.by_num(out)
        self.assertEqual(sorted(t), ["01", "02"])
        self.assertEqual(t["02"]["blocked_by"], ["01"])
        self.assertEqual(out["ready"], ["02"])

    # -- text output lists only open blockers (review item 5)

    def test_a_lettered_file_is_a_ticket_and_a_blocker_resolves_to_it(self):
        self.put("05a-w.md", ticket("05a", "W", "None"))
        self.put("06-x.md", ticket("06", "X", "05a (the writer)"))
        code, out, err = self.run_json()
        self.assertEqual(code, 0, err)
        t = self.by_num(out)
        self.assertEqual(t["06"]["open_blockers"], ["05a"])
        self.assertEqual(out["ready"], ["05a"])

    def test_05_and_05a_are_distinct(self):
        self.put("05-i.md", ticket("05", "I", "None"))
        self.put("05a-w.md", ticket("05a", "W", "05"))
        self.put("06-x.md", ticket("06", "X", "05a"))
        code, out, err = self.run_json()
        self.assertEqual(code, 0, err)
        t = self.by_num(out)
        self.assertEqual(t["05a"]["open_blockers"], ["05"])
        self.assertEqual(t["06"]["open_blockers"], ["05a"])

    def test_ids_sort_by_number_then_letter(self):
        for name, num in (("06-x.md", "06"), ("05b-b.md", "05b"), ("100-z.md", "100"),
                          ("05-i.md", "05"), ("99-y.md", "99"), ("05a-a.md", "05a")):
            self.put(name, ticket(num, "T", "None"))
        code, out, err = self.run_json()
        self.assertEqual(code, 0, err)
        self.assertEqual([t["num"] for t in out["tickets"]], ["05", "05a", "05b", "06", "99", "100"])
        self.assertEqual(out["ready"], ["05", "05a", "05b", "06", "99", "100"])

    def test_an_index_ticket_is_ready_only_when_every_part_is_done(self):
        self.put("05-i.md", ticket("05", "I", "05a, 05b, 05c (an index; the work is in the three)"))
        self.put("05a-a.md", ticket("05a", "A", "None", status="done (merged)"))
        self.put("05b-b.md", ticket("05b", "B", "05a", status="done (merged)"))
        self.put("05c-c.md", ticket("05c", "C", "05b"))
        code, out, err = self.run_json()
        self.assertEqual(code, 0, err)
        t = self.by_num(out)
        self.assertEqual((t["05"]["state"], t["05"]["open_blockers"]), ("waiting", ["05c"]))
        self.assertEqual(out["ready"], ["05c"])
        self.put("05c-c.md", ticket("05c", "C", "05b", status="done"))
        code, out, err = self.run_json()
        self.assertEqual(out["ready"], ["05"])

    def test_an_unknown_lettered_id_is_reported(self):
        self.put("05-i.md", ticket("05", "I", "05a, 05b"))
        self.put("05a-a.md", ticket("05a", "A", "None"))
        code, out, err = self.run_json()
        self.assertEqual(code, 2)
        self.assertIn("05b", err)
        self.assertIn("no ticket file", err)

    def test_a_ticket_cannot_block_on_its_own_letter(self):
        self.put("05a-a.md", ticket("05a", "A", "05a"))
        code, out, err = self.run_json()
        self.assertEqual(code, 2)
        self.assertIn("blocks itself", err)

    def test_claim_takes_a_lettered_ticket(self):
        self.put("05-i.md", ticket("05", "I", "05a"))
        self.put("05a-a.md", ticket("05a", "A", "None"))
        r = subprocess.run([sys.executable, str(FRONTIER), "claim", str(self.dir), "05a", "Ada"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("**Claimed by:** Ada", (self.dir / "05a-a.md").read_text())
        self.assertNotIn("Claimed by", (self.dir / "05-i.md").read_text())

    def test_a_word_after_a_number_is_not_a_letter_suffix(self):
        self.put("01-a.md", ticket("01", "A", "None"))
        self.put("02-b.md", ticket("02", "B", "01st attempt is done by hand"))
        code, out, err = self.run_json()
        self.assertEqual(code, 2)
        self.assertIn("02-b.md:5", err)
        self.assertNotIn("no ticket file", err)

    def test_text_waiting_lists_only_open_blockers(self):
        self.put("01-a.md", ticket("01", "A", "None", status="done"))
        self.put("02-b.md", ticket("02", "B", "None"))
        self.put("03-c.md", ticket("03", "C", "\n- 01: A\n- 02: B"))
        r = subprocess.run([sys.executable, str(FRONTIER), str(self.dir)],
                           capture_output=True, text=True)
        self.assertIn("03  after 02", r.stdout)
        self.assertNotIn("after 01", r.stdout)


FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
d = os.environ["FAKE_GH_DIR"]
args = [a for a in sys.argv[1:] if a != "--paginate"]
assert args[0] == "api", args
args = args[1:]
method = "GET"
if args[0] in ("-X", "--method"):
    method, args = args[1], args[2:]
path = args[0]
with open(os.path.join(d, "calls.log"), "a") as f:
    f.write(json.dumps([method, path] + args[1:]) + "\n")
if method == "POST":
    print("{}")
    sys.exit(0)
data = json.load(open(os.path.join(d, "repo.json")))
if path not in data:
    print(json.dumps({"message": "Not Found"}))
    sys.exit(1)
val = data[path]
for page in (val["__pages__"] if isinstance(val, dict) and "__pages__" in val else [val]):
    print(json.dumps(page))
'''


def issue(n, title, state="open", labels=()):
    return {"number": n, "title": title, "state": state,
            "labels": [{"name": l} for l in labels]}


class GitHubFrontier(unittest.TestCase):
    """`gh:owner/repo#N`: the sub-issues of issue N, blocked by GitHub's native dependencies."""

    SRC = "gh:acme/app#10"

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="frontier-gh-"))
        (self.dir / "gh").write_text(FAKE_GH)
        (self.dir / "gh").chmod(0o755)
        self.env = dict(__import__("os").environ, FAKE_GH_DIR=str(self.dir),
                        PATH="%s:%s" % (self.dir, __import__("os").environ["PATH"]))

    def tearDown(self):
        shutil.rmtree(self.dir)

    def repo(self, subs, blocked_by):
        data = {"repos/acme/app/issues/10/sub_issues": subs}
        for s in subs:
            data["repos/acme/app/issues/%d/dependencies/blocked_by" % s["number"]] = \
                blocked_by.get(s["number"], [])
            data["repos/acme/app/issues/%d" % s["number"]] = s
        (self.dir / "repo.json").write_text(json.dumps(data))

    def run_json(self):
        r = subprocess.run([sys.executable, str(FRONTIER), "--json", self.SRC],
                           capture_output=True, text=True, env=self.env)
        return r.returncode, (json.loads(r.stdout) if r.stdout.strip() else None), r.stderr

    def test_native_dependencies_decide_the_frontier(self):
        api, ui, docs = issue(11, "API"), issue(12, "UI", labels=["worker:Ada"]), issue(13, "Docs")
        done = issue(14, "Schema", state="closed")
        self.repo([api, ui, docs, done], {11: [done], 13: [api, ui]})
        code, out, err = self.run_json()
        self.assertEqual(code, 0, err)
        self.assertEqual(out["ready"], ["11"])
        t = {x["num"]: x for x in out["tickets"]}
        self.assertEqual(t["12"]["state"], "claimed")
        self.assertEqual(t["12"]["claimed_by"], "Ada")
        self.assertEqual(t["13"]["open_blockers"], ["11", "12"])
        self.assertEqual(t["14"]["state"], "done")

    def test_an_issue_marked_for_a_person_is_not_ready(self):
        api = dict(issue(11, "API"), body="**Status:** ready-for-human\n")
        self.repo([api, issue(12, "UI", labels=["ready-for-human"])], {})
        code, out, err = self.run_json()
        self.assertEqual(code, 0, err)
        self.assertEqual(([t["state"] for t in out["tickets"]], out["ready"]), (["for-human"] * 2, []))

    def test_tracker_lines_name_issue_numbers_as_github_has_them(self):
        self.repo([issue(7, "A"), issue(1000, "B")], {})
        (self.dir / "track.md").write_text("## Open blockers\n\n- #7 owner\n- #1000 owner\n")
        r = subprocess.run([sys.executable, str(FRONTIER), "--tracker", str(self.dir / "track.md"), self.SRC],
                           capture_output=True, text=True, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_an_open_blocker_outside_the_map_is_external(self):
        other = {"number": 99, "title": "Infra", "state": "open",
                 "html_url": "https://github.com/acme/infra/issues/99"}
        self.repo([issue(11, "API")], {11: [other]})
        code, out, _ = self.run_json()
        self.assertEqual(out["ready"], [])
        self.assertEqual(out["external"], [{"num": "11", "what": "https://github.com/acme/infra/issues/99",
                                            "id": "acme/infra#99", "party": None, "closed": False}])

    def test_a_blocker_in_another_repo_with_a_local_number_is_external(self):
        local, other = issue(11, "API", state="closed"), {
            "number": 11, "title": "Infra", "state": "open",
            "html_url": "https://github.com/acme/infra/issues/11"}
        self.repo([local, issue(12, "UI")], {12: [other]})
        code, out, err = self.run_json()
        self.assertEqual(code, 0, err)
        self.assertEqual(out["ready"], [])
        self.assertEqual(out["external"], [{"num": "12", "what": "https://github.com/acme/infra/issues/11",
                                            "id": "acme/infra#11", "party": None, "closed": False}])

    def test_a_closed_outside_blocker_and_the_issue_fields(self):
        other = {"number": 99, "title": "Infra", "state": "closed",
                 "html_url": "https://github.com/acme/infra/issues/99"}
        api = dict(issue(11, "API"), updated_at="2026-04-05T10:00:00Z",
                   html_url="https://github.com/acme/app/issues/11",
                   body="Text\n\n**Party:** client-a\n**Person:** Ann Example\n")
        self.repo([api], {11: [other]})
        code, out, err = self.run_json()
        self.assertEqual(code, 0, err)
        t = out["tickets"][0]
        self.assertEqual((t["path"], t["last_update"], t["party"], t["person"]),
                         ("https://github.com/acme/app/issues/11", "2026-04-05", "client-a", "Ann Example"))
        self.assertEqual(t["external"], [{"id": "acme/infra#99", "party": None, "closed": True,
                                          "what": "https://github.com/acme/infra/issues/99"}])
        self.assertEqual(out["external"], [])

    def test_no_sub_issues_fails_the_input_check(self):
        self.repo([], {})
        code, _, err = self.run_json()
        self.assertEqual(code, 2)
        self.assertIn("no sub-issues", err)

    def claim(self, num, name="Mei"):
        return subprocess.run([sys.executable, str(FRONTIER), "claim", self.SRC, num, name],
                              capture_output=True, text=True, env=self.env)

    def posts(self):
        return [c for c in (json.loads(l) for l in (self.dir / "calls.log").read_text().splitlines())
                if c[0] == "POST"]

    def test_claim_creates_the_label_then_adds_it(self):
        self.repo([issue(11, "API")], {})
        r = self.claim("11")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.posts(), [
            ["POST", "repos/acme/app/labels", "-f", "name=worker:Mei"],
            ["POST", "repos/acme/app/issues/11/labels", "-f", "labels[]=worker:Mei"]])

    def test_claim_refuses_a_blocked_sub_issue(self):
        api, docs = issue(11, "API"), issue(13, "Docs")
        self.repo([api, docs], {13: [api]})
        r = self.claim("13")
        self.assertEqual(r.returncode, 3)
        self.assertIn("not ready", r.stderr)
        self.assertEqual(self.posts(), [])

    def test_claim_refuses_an_issue_outside_the_map(self):
        self.repo([issue(11, "API")], {})
        r = self.claim("42")
        self.assertEqual(r.returncode, 2)
        self.assertIn("not a sub-issue", r.stderr)

    def test_every_page_of_sub_issues_and_blockers_counts(self):
        a, b, c = issue(11, "A"), issue(12, "B"), issue(13, "C")
        data = {"repos/acme/app/issues/10/sub_issues": {"__pages__": [[a, b], [c]]},
                "repos/acme/app/issues/11/dependencies/blocked_by": [],
                "repos/acme/app/issues/12/dependencies/blocked_by": [],
                "repos/acme/app/issues/13/dependencies/blocked_by": {"__pages__": [[a], [b]]}}
        (self.dir / "repo.json").write_text(json.dumps(data))
        code, out, err = self.run_json()
        self.assertEqual(code, 0, err)
        self.assertEqual(out["ready"], ["11", "12"])
        self.assertEqual({t["num"]: t for t in out["tickets"]}["13"]["open_blockers"], ["11", "12"])

    def test_claim_refuses_a_claimed_issue(self):
        self.repo([issue(11, "API", labels=["worker:Ada"])], {})
        r = self.claim("11")
        self.assertEqual(r.returncode, 3)
        self.assertIn("Ada", r.stderr)


if __name__ == "__main__":
    unittest.main()
