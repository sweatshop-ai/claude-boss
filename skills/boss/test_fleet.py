#!/usr/bin/env python3
"""Tests for fleet.py: which tmux pane runs which Claude session, who owns it.

Run: python3 skills/boss/test_fleet.py

The rules are tested through the in-memory adapter; the tmux adapter is tested
against a stub `tmux` on PATH. No test reads or changes a real pane.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import boss_store  # noqa: E402
import fleet  # noqa: E402


def setUpModule():
    # view() reads the ledgers under the config directory: never the real one.
    global _OLD_CFG
    _OLD_CFG = os.environ.get("CLAUDE_CONFIG_DIR")
    os.environ["CLAUDE_CONFIG_DIR"] = tempfile.mkdtemp()
    unittest.addModuleCleanup(shutil.rmtree, os.environ["CLAUDE_CONFIG_DIR"])


def tearDownModule():
    if _OLD_CFG is None:
        os.environ.pop("CLAUDE_CONFIG_DIR", None)
    else:
        os.environ["CLAUDE_CONFIG_DIR"] = _OLD_CFG


def rec(sid, pane, name="", started=1000, status="idle"):
    return {"sessionId": sid, "tmux": "boss:@1.%s" % pane, "name": name,
            "startedAt": started, "status": status, "pid": 1}


class WhichSessionRunsInAPane(unittest.TestCase):
    def test_a_pane_runs_the_session_whose_record_names_it(self):
        tmux = fleet.MemoryTmux([fleet.Pane("%5"), fleet.Pane("%6")])
        seats = fleet.view(tmux, [rec("s-wanda", "%5", "Wanda")])
        self.assertEqual([(s.pane.id, s.session and s.session["name"]) for s in seats],
                         [("%5", "Wanda"), ("%6", None)])

    def test_two_sessions_on_one_pane_the_oldest_wins_and_the_flag_explains(self):
        # A claude started from inside Wanda's pane inherits its TMUX_PANE.
        tmux = fleet.MemoryTmux([fleet.Pane("%5")])
        child = rec("s-casimir", "%5", "Casimir", started=1792943232302)
        own = rec("s-wanda", "%5", "Wanda", started=1792940000000)
        [seat] = fleet.view(tmux, [child, own])
        self.assertEqual(seat.session["name"], "Wanda")
        self.assertEqual(seat.flags(), ["shared-pane"])
        why = seat.explain()
        self.assertIn("2 live sessions", why)
        self.assertIn("Wanda", why)
        self.assertIn("Casimir (s-casimir", why)
        self.assertIn("oldest", why)

    def test_a_pane_with_one_session_has_no_flag_and_nothing_to_explain(self):
        [seat] = fleet.view(fleet.MemoryTmux([fleet.Pane("%5")]), [rec("s-wanda", "%5", "Wanda")])
        self.assertEqual((seat.flags(), seat.explain()), ([], ""))


class WhoOwnsAPane(unittest.TestCase):
    def test_a_boss_owns_the_panes_it_stamped_but_not_its_own(self):
        tmux = fleet.MemoryTmux([fleet.Pane("%1"), fleet.Pane("%5"), fleet.Pane("%6"),
                                 fleet.Pane("%7", owner="%9")])
        for pane in ("%1", "%5"):
            tmux.stamp(pane, "%1")
        seats = fleet.view(tmux, [])
        self.assertEqual([s.pane.id for s in fleet.owned(seats, "%1")], ["%5"])
        self.assertEqual([s.pane.id for s in fleet.owned(seats, "%9")], ["%7"])

    def test_a_pane_still_marked_concierge_is_no_worker(self):
        # The role survives an upgrade in tmux state: it takes no ticket and counts against no cap.
        tmux = fleet.MemoryTmux([fleet.Pane("%1"), fleet.Pane("%5"), fleet.Pane("%6", role="concierge")])
        for pane in ("%1", "%5", "%6"):
            tmux.stamp(pane, "%1")
        seats = fleet.view(tmux, [])
        self.assertEqual([s.pane.id for s in fleet.workers(seats, "%1")], ["%5"])

    def test_no_boss_pane_owns_nothing(self):
        tmux = fleet.MemoryTmux([fleet.Pane("%5", owner="")])
        self.assertEqual(fleet.owned(fleet.view(tmux, []), ""), [])

    def test_a_session_is_found_by_its_id(self):
        tmux = fleet.MemoryTmux([fleet.Pane("%1"), fleet.Pane("%5")])
        seats = fleet.view(tmux, [rec("s-boss", "%1", "Lucas"), rec("s-wanda", "%5", "Wanda")])
        self.assertEqual(fleet.seat_of(seats, sid="s-boss").pane.id, "%1")
        self.assertEqual(fleet.seat_of(seats, pane="%5").session["name"], "Wanda")
        self.assertIsNone(fleet.seat_of(seats, sid="nobody"))

    def test_a_younger_session_on_a_shared_pane_is_found_too(self):
        tmux = fleet.MemoryTmux([fleet.Pane("%5")])
        seats = fleet.view(tmux, [rec("s-wanda", "%5", "Wanda", 1), rec("s-kid", "%5", "Kid", 2)])
        self.assertEqual(fleet.seat_of(seats, sid="s-kid").pane.id, "%5")


def bg(sid, name="", job="j1", started=2000, status="idle"):
    return {"sessionId": sid, "kind": "bg", "jobId": job, "tmux": None, "name": name,
            "startedAt": started, "status": status, "pid": 1}


class BackgroundWorkers(unittest.TestCase):
    """A `claude --bg` worker has no pane: the track's ledger says it is the boss's."""

    def setUp(self):
        self.cfg = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.cfg)
        boss_store.register("s-boss", "alpha", cfg=self.cfg)

    def ledger(self, *rows, track="alpha"):
        path = self.cfg / "pm" / (track + ".bg-workers")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(r if isinstance(r, str) else json.dumps(r) + "\n" for r in rows))

    def row(self, sid, name, job="j1", role=""):
        return {"sid": sid, "jobId": job, "name": name, "cwd": "/w/api", "model": "opus",
                "role": role, "spawned_at": 1}

    def view(self, *sessions):
        panes = [fleet.Pane("%1", owner="%1", command="claude"),
                 fleet.Pane("%5", owner="%1", command="claude")]
        recs = [rec("s-boss", "%1", "Lucas"), rec("s-wanda", "%5", "Wanda")] + list(sessions)
        return fleet.view(fleet.MemoryTmux(panes), recs, cfg=self.cfg)

    def names(self, seats):
        return [s.session and s.session["name"] for s in seats]

    def test_a_pane_worker_and_a_ledger_worker_are_both_the_bosses(self):
        self.ledger(self.row("s-bo", "Bo", job="j7"))
        seats = self.view(bg("s-bo", "Bo", job="j7"))
        self.assertEqual(self.names(fleet.workers(seats, "%1")), ["Wanda", "Bo"])
        self.assertEqual(self.names(fleet.owned(seats, "%1")), ["Wanda", "Bo"])
        seat = fleet.seat_of(seats, sid="s-bo")
        self.assertEqual((seat.pane.id, seat.pane.coord, seat.job), ("", "", "j7"))

    def test_a_bg_session_not_in_the_ledger_is_not_owned(self):
        self.ledger(self.row("s-bo", "Bo"))
        seats = self.view(bg("s-bo", "Bo"), bg("s-stray", "Stray", job="j9"))
        self.assertEqual(self.names(fleet.owned(seats, "%1")), ["Wanda", "Bo"])
        self.assertIsNone(fleet.seat_of(seats, sid="s-stray"))

    def test_a_ledger_row_whose_record_is_gone_reads_as_gone_not_idle(self):
        self.ledger(self.row("s-bo", "Bo", job="j7"))
        gone = [s for s in fleet.workers(self.view(), "%1") if s.job]
        self.assertEqual([(s.session, s.pane.command, s.pane.mirror, s.job) for s in gone],
                         [(None, "gone", "Bo", "j7")])

    def test_a_session_that_is_not_bg_does_not_fill_a_ledger_row(self):
        self.ledger(self.row("s-bo", "Bo"))
        seats = self.view(dict(bg("s-bo", "Bo"), kind="interactive"))
        self.assertEqual([s.session for s in seats if s.job], [None])

    def test_a_record_without_a_name_takes_the_ledgers(self):
        self.ledger(self.row("s-bo", "Bo"))
        seats = self.view(bg("s-bo", ""))
        self.assertEqual(fleet.seat_of(seats, sid="s-bo").session["name"], "Bo")

    def test_a_ledger_worker_never_shares_a_pane(self):
        # A bg session can inherit TMUX_PANE from whatever started its daemon.
        self.ledger(self.row("s-bo", "Bo"))
        seats = self.view(dict(bg("s-bo", "Bo", started=1), tmux="boss:@1.%5"))
        self.assertEqual(self.names(seats), ["Lucas", "Wanda", "Bo"])
        self.assertEqual([s.flags() for s in seats], [[], [], []])

    def test_a_bg_session_in_no_ledger_never_takes_a_pane(self):
        panes = [fleet.Pane("%1"), fleet.Pane("%6", owner="%1")]
        stray = dict(bg("s-stray", "Stray"), tmux="boss:@1.%6")
        seats = fleet.view(fleet.MemoryTmux(panes), [stray], cfg=self.cfg)
        self.assertEqual([s.session for s in fleet.owned(seats, "%1")], [None])

    def test_a_boss_record_naming_a_pane_that_is_gone_owns_nothing(self):
        self.ledger(self.row("s-bo", "Bo"))
        boss_store.register("s-new", "alpha", cfg=self.cfg)
        seats = self.view(bg("s-bo", "Bo"), rec("s-new", "%99", "New", started=9000))
        self.assertEqual(fleet.seat_of(seats, sid="s-bo").pane.owner, "%1")

    def test_a_line_cut_inside_a_character_loses_that_line_only(self):
        self.ledger(self.row("s-bo", "Bo"))
        with open(self.cfg / "pm" / "alpha.bg-workers", "ab") as fh:
            fh.write(b'{"name": "\xc3')
        self.assertEqual([s.pane.mirror for s in self.view() if s.job], ["Bo"])

    def test_a_boss_file_that_is_no_text_does_not_break_the_roster(self):
        (self.cfg / "pm" / ".boss-sessions" / "s-wanda").write_bytes(b"\xff\xfe\n")
        self.assertEqual(self.names(self.view()), ["Lucas", "Wanda"])
        self.ledger(self.row("s-bo", "Bo"))
        self.assertEqual(self.names(fleet.owned(self.view(bg("s-bo", "Bo")), "%1")), ["Wanda", "Bo"])

    def test_one_sid_in_two_ledgers_is_a_seat_in_each(self):
        self.ledger(self.row("s-bo", "Bo", job="j1"))
        self.ledger(self.row("s-bo", "Bo", job="j2"), track="beta")
        self.assertEqual([s.job for s in self.view(bg("s-bo", "Bo")) if s.job], ["j1", "j2"])

    def test_a_ledger_belongs_to_the_boss_of_its_track(self):
        self.ledger(self.row("s-bo", "Bo"), track="beta")
        seats = self.view(bg("s-bo", "Bo"))
        self.assertEqual(self.names(fleet.owned(seats, "%1")), ["Wanda"])
        self.assertEqual(fleet.seat_of(seats, sid="s-bo").pane.owner, "")

    def test_a_broken_line_loses_that_line_only_and_the_last_row_of_a_sid_wins(self):
        self.ledger("{not json\n", "[1]\n", {"name": "no sid"}, {"sid": "s-x", "name": "no job"},
                    self.row("s-bo", "Bo", job="old"), self.row("s-bo", "Bo", job="new"))
        self.assertEqual([s.job for s in self.view() if s.job], ["new"])

    def bgseats(self, seats):
        return [s for s in seats if s.job or s.refused]

    def test_a_row_whose_job_id_is_not_a_plain_word_keeps_its_seat_without_the_id(self):
        bad = ["j7.1", "j:7", "j7; true", "--help"]
        self.ledger(self.row("s-ok", "Ok", job="a-B_9"), "{not json\n",
                    *[self.row("s-%d" % i, "Bo%d" % i, job=j) for i, j in enumerate(bad)])
        sessions = [bg("s-ok", "Ok")] + [bg("s-%d" % i, "Bo%d" % i) for i in range(len(bad))]
        seats = self.view(*sessions)
        mine = self.bgseats(seats)
        self.assertEqual([s.pane.mirror for s in mine], ["Ok", "Bo0", "Bo1", "Bo2", "Bo3"])
        self.assertEqual([s.job for s in mine], ["a-B_9", "", "", "", ""])
        self.assertEqual([s.refused for s in mine], [(), (3,), (4,), (5,), (6,)])
        for s in mine[1:]:
            self.assertEqual(s.flags(), ["refused-id"])
            self.assertIn("ledger line", s.explain())
            self.assertNotIn("j7", s.explain())
        # still the boss's: counted in the team, found by its session
        self.assertEqual(len(fleet.workers(seats, "%1")), 1 + 5)
        self.assertIsNotNone(fleet.seat_of(seats, sid="s-0"))

    def test_an_empty_job_id_finds_no_row_not_the_first_refused_one(self):
        import boss_bg
        self.ledger(self.row("s-bo", "Bo", job="j.1"))
        old = os.environ["CLAUDE_CONFIG_DIR"]
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.cfg)
        try:
            self.assertIsNone(boss_bg.row_of(""))
        finally:
            os.environ["CLAUDE_CONFIG_DIR"] = old

    def test_a_lines_key_in_the_file_is_not_trusted(self):
        self.ledger(dict(self.row("s-bo", "Bo", job="j1"), lines=1))
        [seat] = self.bgseats(self.view(bg("s-bo", "Bo")))
        self.assertEqual((seat.job, seat.refused, seat.track), ("j1", (), "alpha"))

    def test_an_id_over_forty_characters_is_a_plain_word_to_a_command(self):
        self.ledger(self.row("s-bo", "Bo", job="j" * 60))
        [seat] = self.bgseats(self.view(bg("s-bo", "Bo")))
        self.assertEqual((seat.job, seat.refused), ("j" * 60, ()))

    def test_the_lines_to_fix_are_every_line_of_the_sid_as_the_last_row_alone_is_judged(self):
        self.ledger(self.row("s-bo", "Bo", job="old"), self.row("s-bo", "Bo", job="j.1"),
                    self.row("s-cy", "Cy", job="c.1"), self.row("s-cy", "Cy", job="new"))
        seats = self.bgseats(self.view(bg("s-bo", "Bo"), bg("s-cy", "Cy")))
        self.assertEqual([(s.job, s.refused) for s in seats], [("", (1, 2)), ("new", ())])

    def test_no_pane_id_finds_no_background_seat(self):
        self.ledger(self.row("s-bo", "Bo"))
        self.assertIsNone(fleet.seat_of(self.view(bg("s-bo", "Bo")), pane=""))


# Prints what list-panes would for the format it is given: a stub cannot
# expand #{...}, so it answers the one format fleet.Tmux sends.
STUB_TMUX = r'''#!/usr/bin/env bash
printf '%s\n' "$*" >> "$STUB_DIR/calls"
[[ -f "$STUB_DIR/fails" ]] && exit 1
[[ "$1" == list-panes ]] && cat "$STUB_DIR/panes"
exit 0
'''


class TheTmuxAdapter(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        (self.dir / "tmux").write_text(STUB_TMUX)
        os.chmod(self.dir / "tmux", 0o755)
        self.env = {"PATH": "%s:%s" % (self.dir, os.environ["PATH"]), "STUB_DIR": str(self.dir)}
        self.old = {k: os.environ.get(k) for k in self.env}
        os.environ.update(self.env)

    def tearDown(self):
        for k, v in self.old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def calls(self):
        return (self.dir / "calls").read_text().splitlines()

    def test_unset_options_read_as_empty_and_never_shift_a_field(self):
        (self.dir / "panes").write_text(
            "%1\tboss:0.0\t%1\tclaude\t/home/x\t-\t-\n"
            "%5\tboss:0.1\t%1\tbash\t/home/y\tWanda\t-\n"
            "%6\tmail:1.0\t-\tclaude\t/home/z\t-\t-\n")
        panes = fleet.Tmux().panes()
        self.assertEqual(panes[1], fleet.Pane("%5", "boss:0.1", "%1", "bash", "/home/y", "Wanda"))
        self.assertEqual((panes[2].owner, panes[2].mirror, panes[2].coord), ("", "", "mail:1.0"))
        # every option is wrapped so tmux prints "-", never an empty field
        fmt = self.calls()[0]
        self.assertIn("#{?@boss_pane,#{@boss_pane},-}", fmt)
        self.assertIn("#{?@worker_name,#{@worker_name},-}", fmt)

    def test_the_pane_listing_reads_the_address_not_the_title(self):
        # Ticket 40: @custom_title carries the owner's role label.
        self.assertNotIn("@custom_title", fleet.FORMAT)
        self.assertIn("@worker_name", fleet.FORMAT)

    def test_a_server_with_no_panes_is_an_empty_fleet(self):
        (self.dir / "panes").write_text("")
        self.assertEqual(fleet.Tmux().panes(), [])

    def test_a_tmux_that_fails_is_not_an_empty_fleet(self):
        (self.dir / "fails").touch()
        with self.assertRaises(fleet.TmuxUnavailable):
            fleet.Tmux().panes()

    def test_a_stamp_sets_the_pane_option(self):
        fleet.Tmux().stamp("%5", "%1")
        self.assertEqual(self.calls(), ["set-option -p -t %5 @boss_pane %1"])


class TwoServersOneConfigDirectory(unittest.TestCase):
    """Ticket 07: a record names its pane `session:@window.%pane`; `%N` alone repeats across servers."""

    def test_a_record_of_another_server_with_the_same_pane_id_is_not_this_servers_session(self):
        mine = fleet.Pane("%5", key="boss-a:@1.%5")
        other = rec("s-other", "%5", "Other")          # "boss:@1.%5": another server's session
        [seat] = fleet.view(fleet.MemoryTmux([mine]), [other])
        self.assertIsNone(seat.session)

    def test_the_record_whose_full_address_matches_is_the_session(self):
        mine = fleet.Pane("%5", key="boss:@1.%5")
        [seat] = fleet.view(fleet.MemoryTmux([mine]), [rec("s-wanda", "%5", "Wanda")])
        self.assertEqual(seat.session["name"], "Wanda")

    def test_a_boss_of_the_other_server_does_not_own_the_ledger_rows(self):
        orig = boss_store.track_of
        boss_store.track_of = lambda sid, cfg=None: "t" if sid == "s-other" else ""
        try:
            mine = fleet.Pane("%5", key="boss-a:@1.%5")
            self.assertEqual(fleet.track_boss(fleet.MemoryTmux([mine]), [rec("s-other", "%5")], "t"), "")
        finally:
            boss_store.track_of = orig

    def test_a_renamed_session_keeps_its_workers_when_the_process_sits_under_the_pane(self):
        mine = fleet.Pane("%5", key="renamed:@1.%5", pid=os.getppid())
        r = dict(rec("s-wanda", "%5", "Wanda"), pid=os.getpid())
        [seat] = fleet.view(fleet.MemoryTmux([mine]), [r])
        self.assertEqual(seat.session["name"], "Wanda")

    def test_a_window_linked_into_two_sessions_accepts_both_addresses(self):
        a = fleet.Pane("%5", key="boss:@1.%5")
        b = fleet.Pane("%5", key="other:@1.%5")
        seats = fleet.view(fleet.MemoryTmux([a, b]), [rec("s-wanda", "%5", "Wanda")])
        self.assertEqual([s.session and s.session["name"] for s in seats], ["Wanda", "Wanda"])

    def test_the_listing_asks_tmux_for_the_full_address(self):
        self.assertIn("#{session_name}:#{window_id}.#{pane_id}", fleet.FORMAT)


class NoTmuxServer(unittest.TestCase):
    def test_the_fleet_is_unknown_even_with_a_background_worker_on_the_ledger(self):
        # Closed, not fixed: listing the background workers alone would read as the whole fleet,
        # and a park on a pane worker's name would then count it as ended.
        class Down:
            def panes(self):
                raise fleet.TmuxUnavailable("down")
        with self.assertRaises(fleet.TmuxUnavailable):
            fleet.view(Down(), [{"sessionId": "b1", "kind": "bg"}])


if __name__ == "__main__":
    unittest.main()
