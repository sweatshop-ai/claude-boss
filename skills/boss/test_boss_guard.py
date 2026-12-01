#!/usr/bin/env python3
"""Tests for boss-guard.py, the PreToolUse guard on boss sessions.

Run: python3 skills/boss/test_boss_guard.py

Every test runs the hook the way the harness does — as a process, JSON on
stdin — against a throwaway CLAUDE_CONFIG_DIR. Nothing here touches the real
~/.claude/pm.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

GUARD = Path(__file__).resolve().parent / "boss-guard.py"
sys.path.insert(0, str(GUARD.parent.parent.parent / "routines"))


class GuardCase(unittest.TestCase):
    """A boss session registered in a scratch config dir."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="boss-guard-test-")
        self.cfg = Path(self.tmp)
        self.markers = self.cfg / "pm" / ".boss-sessions"
        self.markers.mkdir(parents=True)
        self.sid = "11111111-2222-3333-4444-555555555555"
        (self.markers / self.sid).write_text("demo\n", encoding="utf-8")
        # `~/.claude/pm` in a command resolves under the scratch dir, and it exists
        (self.cfg / ".claude" / "pm").mkdir(parents=True)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def fire(self, command="rm -rf build", tool="Bash", sid=None, tool_input=None, agent=False):
        """One PreToolUse call. Returns the additionalContext, or '' if silent."""
        if tool_input is None:
            tool_input = ({"command": command} if tool == "Bash"
                          else {"file_path": command})
        payload = {
            "session_id": sid or self.sid,
            "hook_event_name": "PreToolUse",
            "tool_name": tool,
            "tool_input": tool_input,
        }
        if agent:
            payload.update(agent_id="a1", agent_type="Explore")
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.cfg), HOME=str(self.cfg))
        res = subprocess.run([sys.executable, str(GUARD)], input=json.dumps(payload),
                             capture_output=True, text=True, env=env, timeout=15)
        self.assertEqual(res.returncode, 0, res.stderr)
        out = res.stdout.strip()
        if not out:
            return ""
        return json.loads(out)["hookSpecificOutput"]["additionalContext"]

    def log_lines(self):
        f = self.cfg / "pm" / "boss-guard.log"
        if not f.exists():
            return []
        return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]


class Deduplication(GuardCase):
    """2,589 firings over 14 days repeated one 330-character sentence."""

    def test_full_text_once_then_never_again(self):
        first = self.fire("rm -rf build")
        self.assertIn("is implementation work", first)
        self.assertIn("Dispatch it to a worker", first)

        second = self.fire("rm -rf dist")
        self.assertNotIn("Dispatch it to a worker", second,
                         "the full sentence repeated on the second firing")

    def test_every_firing_is_still_logged(self):
        for i in range(5):
            self.fire("touch f%d" % i)
        self.assertEqual(len(self.log_lines()), 5,
                         "the log is the evidence base and must stay complete")

    def test_a_runaway_is_still_visible(self):
        """Silence after one nudge hides a boss doing 725 of these."""
        said = [bool(self.fire("touch f%d" % i)) for i in range(1, 40)]
        # firings 2, 4, 8, 16, 32 speak; the rest are silent.
        spoke = [i + 1 for i, v in enumerate(said) if v]
        self.assertEqual(spoke, [1, 2, 4, 8, 16, 32])

    def test_the_repeat_is_a_count_not_the_sentence(self):
        self.fire("touch a")
        second = self.fire("touch b")
        self.assertNotIn("Dispatch it to a worker", second)
        self.assertIn("2nd", second)
        self.assertLess(len(second), 160, "the repeat must stay short")


class Scope(GuardCase):
    """What the guard must go on doing, dedup or not."""

    def test_each_session_gets_its_own_first_warning(self):
        other = "99999999-8888-7777-6666-555555555555"
        (self.markers / other).write_text("other\n", encoding="utf-8")
        self.fire("touch a")
        self.assertIn("Dispatch it to a worker", self.fire("touch b", sid=other),
                      "a second boss inherited the first one's counter")

    def test_a_session_with_no_marker_is_left_alone(self):
        self.assertEqual(self.fire("rm -rf /", sid="not-a-boss"), "")
        self.assertEqual(self.log_lines(), [])

    def test_allowed_commands_never_spend_the_budget(self):
        for _ in range(4):
            self.assertEqual(self.fire("gh pr list"), "")
        self.assertIn("Dispatch it to a worker", self.fire("touch x"),
                      "coordination calls consumed the one full warning")


class Precision(GuardCase):
    """1,227 of the 2,589 logged firings named a coordination tool.

    The guard was scolding the boss for running the boss's own commands.
    """

    def test_the_bosss_own_tools_are_coordination(self):
        for cmd in ("boss-goal next demo",
                    "${CLAUDE_PLUGIN_ROOT}/skills/boss/bin/boss-goal status demo",
                    "boss-start demo",
                    "boss-unask list demo",
                    "boss-park demo Ada --until ticket:12",
                    "boss-ask demo q7 --wait",
                    "boss-ask demo q7 --asker Ada --option 'Yes::ships today' --option 'No' --recommend 'Yes'"
                    " <<'END_OF_QUESTION'\nShip?\nEND_OF_QUESTION",
                    "${CLAUDE_PLUGIN_ROOT}/skills/boss/bin/boss-park demo --list",
                    "printf '%s\\n' x | ${CLAUDE_PLUGIN_ROOT}/skills/boss/bin/boss-unask record demo k",
                    "/opt/whatever/claude-team/hooks/team-line abc --did x --n 0"):
            self.assertEqual(self.fire(cmd), "", "scolded for `%s`" % cmd)

    def test_the_heredoc_form_the_skill_teaches_is_not_scolded(self):
        cmd = "boss-unask record demo merge-go-ahead <<'END_OF_OWNER_REPORT_8c41f7'\nMerge PR 5, shall I?\n--- owner ---\nnot this kind\nEND_OF_OWNER_REPORT_8c41f7"
        self.assertEqual(self.fire(cmd), "")

    def test_a_cd_prefix_does_not_hide_an_allowed_command(self):
        self.assertEqual(self.fire("cd ${CLAUDE_PLUGIN_ROOT}/skills/boss/bin && ./boss-tracker list"), "")

    def test_a_variable_prefix_does_not_hide_an_allowed_command(self):
        self.assertEqual(self.fire("B=${CLAUDE_PLUGIN_ROOT}/skills/boss/bin; $B/boss-goal next demo"), "")

    def test_the_prefix_strip_does_not_wave_through_real_work(self):
        self.assertNotEqual("", self.fire("cd /repo && npm run build"))
        self.assertNotEqual("", self.fire("FOO=1 python3 train.py"))


class ExportPrefix(GuardCase):
    """A boss puts the plugin on its PATH first; 138 flagged calls in 14 days
    began with `export`, and the sessions' own lifecycle calls were among them."""

    def test_an_export_prefix_does_not_hide_an_allowed_command(self):
        for cmd in ('export PATH="/plugin/skills/boss:$PATH"; boss-lifecycle.sh list --mine',
                    'export PATH=/plugin/bin:$PATH && boss-goal next demo'):
            self.assertEqual(self.fire(cmd), "", "scolded for `%s`" % cmd)

    def test_an_export_prefix_does_not_wave_through_real_work(self):
        self.assertNotEqual("", self.fire('export PATH="/x:$PATH"; npm run build'))


class BashWritesToPm(GuardCase):
    """The tracker is the boss's own, by Edit or by shell. An Edit under pm/ was
    never flagged; the same line appended with `printf >>` was."""

    def test_appending_a_line_to_its_own_state_is_coordination(self):
        for cmd in ('echo "- 08:0xZ Hassan: PR 101 merged" >> ~/.claude/pm/action-list.md',
                    "printf '%s\\n' \"- a; b && c\" >> /home/x/.claude/pm/demo.md",
                    'cd /repo && echo done > ~/.claude/pm/demo.state',
                    "cat >> ~/.claude/pm/demo.md <<'EOF'\n- rm -rf build; it's fine\nEOF"):
            self.assertEqual(self.fire(cmd), "", "scolded for `%s`" % cmd)
        self.assertEqual(self.log_lines(), [])

    def test_a_write_to_the_config_dirs_own_pm_counts(self):
        self.assertEqual(self.fire('echo x >> %s/pm/demo.md' % self.cfg), "")

    def test_the_compound_calls_bosses_really_make_are_coordination(self):
        """Measured on 22 boss sessions: the bare write was 5 calls in 4,968.
        The tracker line arrives with its timestamp and the team-line call."""
        for cmd in ('cd ~/.claude/pm; S=$(date -u +%H:%MZ); echo "- $S Kasper: merged" >> action-list.md; '
                    "/x/hooks/team-line abc --did 'done; next' --n 0",
                    "printf '%s\\n' \"- 17:0xZ Farid\" >> ~/.claude/pm/a.md; /x/team-line abc --n 0 < /dev/null",
                    "cd ~/.claude/pm && printf '%s\\n' \"- x\" | /x/bin/boss-tracker append demo | tail -1",
                    "cd ~/.claude/pm && sed -i 's/a/b/' action-list.md",
                    "cd ~/.claude/pm && S=$(date -u +%H:%MZ) && cat >> a.md <<EOF\n- $S done\nEOF",
                    "cat >> ~/.claude/pm/a.md <<'EOF'\n- the $(literal) text\nEOF"):
            self.assertEqual(self.fire(cmd), "", "scolded for `%s`" % cmd)
        self.assertEqual(self.log_lines(), [])

    def test_real_work_beside_a_tracker_line_is_still_flagged(self):
        for cmd in ('cd ~/.claude/pm; echo x >> a.md; cd /repo && npm run build',
                    'cd /repo && echo x >> a.md',
                    "cd /repo && sed -i 's/a/b/' src/app.ts",
                    "cd /repo && python3 - <<'EOF'\nopen('a','w').write('x')\nEOF",
                    "cd ~/.claude/pm && python3 - <<'EOF'\nopen('/repo/src/app.ts','w').write('x')\nEOF",
                    "cd ~/.claude/pm && python3 - <<'EOF'\nimport subprocess\nsubprocess.run(['make'])\nEOF",
                    "S=$(rm -rf build); echo x >> ~/.claude/pm/a.md",
                    'echo a || rm -rf build',
                    'echo a & rm -rf build',
                    '(echo a) ; rm -rf build'):
            before = len(self.log_lines())
            self.fire(cmd)
            self.assertEqual(len(self.log_lines()), before + 1, "not logged: `%s`" % cmd)

    def test_only_a_pure_write_counts(self):
        for cmd in ('echo x >> ~/.claude/pm/a.md; rm -rf build',
                    'echo x >> ~/.claude/pm/a.md && npm run build',
                    'npm run build >> ~/.claude/pm/build.log',
                    'echo x >> ~/.claude/pm/a.md\nrm -rf build',
                    'echo $(rm -rf build) >> ~/.claude/pm/a.md',
                    'echo `rm -rf build` >> ~/.claude/pm/a.md',
                    'echo x >> /repo/src/app.ts',
                    'echo x >> ~/.claude/pm/a.md >> /repo/src/app.ts',
                    'echo x | tee /repo/src/app.ts',
                    "cat >> ~/.claude/pm/a.md <<'EOF'\nbody\nEOF\nrm -rf build",
                    'echo "unterminated >> ~/.claude/pm/a.md'):
            before = len(self.log_lines())
            self.fire(cmd)
            self.assertEqual(len(self.log_lines()), before + 1, "not logged: `%s`" % cmd)


class ClassifierGaps(GuardCase):
    """Codex's six examples on the classifier. It warns and logs; it is no boundary.
    Where the text cannot be read with certainty the call counts as work."""

    def assertLogged(self, cmd):
        before = len(self.log_lines())
        self.fire(cmd)
        self.assertEqual(len(self.log_lines()), before + 1, "not logged: `%s`" % cmd)

    def assertNotLogged(self, cmd):
        # the warning speaks once per session, so silence alone proves nothing after a first firing
        before = len(self.log_lines())
        self.fire(cmd)
        self.assertEqual(len(self.log_lines()), before, "logged: `%s`" % cmd)

    def assertQuiet(self, cmd):
        self.assertEqual(self.fire(cmd), "", "scolded for `%s`" % cmd)

    def test_a_sed_program_other_than_a_plain_substitution_is_work(self):
        for cmd in ("sed -i 'w /repo/src/app.ts' ~/.claude/pm/a.md",
                    "sed -i '1e rm -rf build' ~/.claude/pm/a.md",
                    "sed -i 's/a/b/w /repo/src/app.ts' ~/.claude/pm/a.md",
                    "sed -i 's/a/b/e' ~/.claude/pm/a.md"):
            self.assertLogged(cmd)

    def test_a_plain_substitution_is_still_coordination(self):
        self.assertQuiet("sed -i 's/a/b/g' ~/.claude/pm/a.md")
        self.assertQuiet("sed -i 's|a|b|' ~/.claude/pm/a.md")

    def test_a_heredoc_marker_in_a_comment_hides_nothing(self):
        self.assertLogged("echo x >> ~/.claude/pm/a.md # <<EOF\nnpm test\nEOF")
        self.assertLogged("echo '<<EOF' >> ~/.claude/pm/a.md\nnpm test\nEOF")

    def test_cat_reading_a_real_file_into_the_tracker_is_work(self):
        self.assertLogged("cat /repo/src/app.ts >> ~/.claude/pm/a.md")
        self.assertLogged("cat < /repo/src/app.ts >> ~/.claude/pm/a.md")
        self.assertQuiet("cat ~/.claude/pm/b.md >> ~/.claude/pm/a.md")

    def test_a_filter_after_a_pipe_takes_no_file_operands(self):
        self.assertLogged("echo x | head /repo/src/app.ts")
        self.assertLogged("echo x | head < /repo/src/app.ts")
        self.assertQuiet("cd ~/.claude/pm && printf '%s\\n' x | /x/bin/boss-tracker append demo | head -n 5")
        self.assertQuiet("echo x | cut -d , -f 2 | wc -l")
        self.assertLogged("echo x | wc -c /repo/src/app.ts")      # -c takes a value for head, tail and cut, not wc
        self.assertQuiet("echo x | head -c 5 | wc -c")

    def test_a_cd_that_fails_does_not_own_the_cwd(self):
        self.assertLogged("cd ~/.claude/pm/missing; echo x > src/app.ts")
        self.assertQuiet("cd ~/.claude/pm; echo x > a.md")
        self.assertLogged("cd ~/.claude/pm/missing && true; echo x > src/app.ts")

    def test_a_sed_program_that_hides_commands_behind_a_semicolon_is_work(self):
        # the lazy groups used to take the delimiter and swallow the whole program
        self.assertLogged("sed -i 's/a/b/;e touch /tmp/pwn;s/x/y/' ~/.claude/pm/a.md")
        self.assertLogged("sed -i 's|a|b|;w /repo/src/app.ts;s|x|y|' ~/.claude/pm/a.md")
        self.assertLogged("sed -i 's/a/b/\ne touch /tmp/pwn\ns/x/y/' ~/.claude/pm/a.md")
        self.assertNotLogged("sed -i 's/a;b/c;d/g' ~/.claude/pm/a.md")      # a `;` inside the text is text
        self.assertNotLogged("sed -i 's,a,b,' ~/.claude/pm/a.md")

    def test_a_filter_with_a_long_option_is_work(self):
        self.assertLogged("printf '/repo/src/app.ts\\0' | wc --files0-from=-")
        self.assertLogged("echo x | wc --files0-from /repo/list")
        self.assertLogged("echo x | head --lines=5 /repo/src/app.ts")
        self.assertLogged("echo x | tail -f")
        self.assertLogged("echo x | cut -z")
        self.assertNotLogged("echo x | wc -l")
        self.assertNotLogged("echo x | wc -lw")
        self.assertNotLogged("echo x | head -5")
        self.assertNotLogged("echo x | tail -n +2")
        self.assertNotLogged("echo x | cut -d, -f2")

    def test_a_cd_into_a_missing_dir_joined_by_and_does_not_own_what_follows_the_semicolon(self):
        self.assertLogged("cd ~/.claude/pm/missing && echo skipped > a.md; echo x > src/app.ts")
        self.assertLogged("cd ~/.claude/pm/missing && cd ~/.claude/pm; echo x > src/app.ts")
        self.assertLogged("cd /definitely-missing && cd ~/.claude/pm; echo x > src/app.ts")
        self.assertNotLogged("cd ~/.claude/pm && echo x > a.md; echo y > b.md")
        self.assertNotLogged("cd ~/.claude/pm && echo x > a.md && echo y > b.md")
        self.assertNotLogged("cd ~/.claude/pm && sed -i 's/a/b/' a.md && echo x | wc -l")

    def test_a_heredoc_with_the_redirect_after_the_marker_is_a_heredoc(self):
        self.assertQuiet("cat <<EOF >> ~/.claude/pm/a.md\n- rm -rf build; ok\nEOF")
        self.assertQuiet("cat <<'EOF' >> ~/.claude/pm/a.md\n- $(literal)\nEOF")
        self.assertLogged("cat <<EOF >> ~/.claude/pm/a.md\nbody\nEOF\nnpm test")
        self.assertLogged("cat <<EOF | sh\nnpm test\nEOF")
        self.assertLogged("cat <<EOF >> ~/.claude/pm/a.md; npm test\nbody\nEOF")


class StillFlagged(GuardCase):
    """Opus's bug hunt on PR 43: each of these passed unlogged on some version
    of the statement-by-statement check. An unlogged call costs more than a
    noisy one, since the log is the evidence."""

    def test_each_is_logged(self):
        for cmd in (
                # a prefix joined by && must not carry a call past the check of its statements
                'export PATH=/plugin/bin:$PATH && gh pr checkout 5 && npm test',
                'export PATH=/plugin/bin:$PATH; boss-goal next demo; cd /repo && npm run build',
                'export V=$(./build.sh); gh release create $V',
                'V=$(./build.sh) && gh release create $V',
                # a script's reach cannot be read from its text
                "cd ~/.claude/pm && python3 - <<'EOF'\nimport os\nopen(os.path.expanduser('~/x/a.ts'),'w')\nEOF",
                "cd ~/.claude/pm && python3 - <<'EOF'\nfrom pathlib import Path\n(Path.home()/'x').write_text('x')\nEOF",
                "cd ~/.claude/pm && python3 - <<'EOF'\nopen('../../x/a.ts','w')\nEOF",
                # an unquoted heredoc runs its substitutions
                'cat >> ~/.claude/pm/a.md <<EOF\n- $(npm test 2>&1 | tail -1)\nEOF',
                'cat >> ~/.claude/pm/a.md <<EOF\n`rm -rf build`\nEOF',
                # a herestring is no heredoc
                'echo a <<<EOF\nrm -rf build\nEOF',
                # redirects, wherever they sit
                'echo x | tail -1 > /repo/src/app.ts',
                'echo x >> ~/.claude/pm/a.md; date > /repo/src/app.ts',
                'echo x >> /repo/src/app.ts >> ~/.claude/pm/a.md',
                # after the first statement, a tool's name must be the whole name
                'echo x >> ~/.claude/pm/a.md; gh-deploy.sh',
                'echo x >> ~/.claude/pm/a.md; date.py --build',
                # sed: one own file, nothing else
                'sed -i s/a/b/ /repo/src/app.ts ~/.claude/pm/a.md',
                'sed -i s/a/b/ /repo/src/app.ts > ~/.claude/pm/log',
                'sed -i s/a/b/ ~/.claude/pm/a.md /repo/x',
                # only a plain date is a stamp
                'S=$(date; rm -rf build); echo x >> ~/.claude/pm/a.md',
                'S=$(date-build.sh); echo x >> ~/.claude/pm/a.md',
                'S=$(date -u; npm run build); echo x >> ~/.claude/pm/a.md',
                'S=$(date -u\nnpm run build\n); echo x >> ~/.claude/pm/a.md',
                'cat >> ~/.claude/pm/a.md <<EOF\n- $(date\nnpm test\n)\nEOF',
                # a redirect with no target must not crash the hook
                'echo x >',
                # paths
                'echo x >> ~/.claude/pm/../../x/app.ts',
                'echo x > %s/pm-other/a' % self.cfg,
                'cd ~/.claude/pm/../../x && sed -i s/a/b/ app.ts',
                'cd ~/.claude/pm && echo x >> sub/../../../x/app.ts',
                'cd ~/.claude/pm && echo x >> /repo/src/app.ts',
                'cd ~/.claude/pm; F=/repo/app.ts; echo x >> a$F',
                'cd ~/.claude/pm; cd /repo; echo x >> a.md',
                # reads and lone statements are not writes to own state
                'cat /repo/src/app.ts',
                'tail -1 /repo/src/app.ts',
                'echo x >> ~/.claude/pm/a.md; tail /repo/src/app.ts',
                'cd /repo',
                'echo a || echo b'):
            before = len(self.log_lines())
            self.fire(cmd)
            self.assertEqual(len(self.log_lines()), before + 1, "not logged: `%s`" % cmd)

    def test_a_huge_command_is_flagged_without_parsing(self):
        """Quoted text of 1 MB took 28 s to split; the hook's timeout is 5 s."""
        started = time.monotonic()
        self.fire('echo "%s" >> ~/.claude/pm/a.md' % ("x" * 1_000_000))
        self.assertLess(time.monotonic() - started, 4)
        self.assertEqual(len(self.log_lines()), 1)


class ReadOnlySubagent(GuardCase):
    """An Explore or Plan subagent has no Edit, Write or NotebookEdit, so it is
    coordination: the answer comes back to the boss and nothing is written."""

    def spawn(self, **extra):
        ti = {"description": "inventory", "prompt": "list the open PRs", "run_in_background": True}
        ti.update(extra)
        return self.fire(tool="Agent", tool_input=ti)

    def test_an_unnamed_explore_or_plan_call_is_not_warned(self):
        for kind in ("Explore", "Plan"):
            self.assertEqual(self.spawn(subagent_type=kind), "", kind)

    def test_it_is_still_logged_as_read_only(self):
        self.spawn(subagent_type="Explore")
        self.assertEqual([(l["tool"], l.get("kind")) for l in self.log_lines()],
                         [("Agent", "read-only-subagent")])

    def test_it_spends_none_of_the_warning_budget(self):
        self.spawn(subagent_type="Explore")
        self.assertIn("Dispatch it to a worker", self.fire("touch f"))

    def test_a_subagents_own_calls_are_logged_and_spend_no_budget(self):
        for _ in range(3):
            self.fire(tool_input={"command": "touch f"}, tool="Bash", agent=True)
        self.assertEqual([l.get("kind") for l in self.log_lines()], ["subagent-call"] * 3)
        self.assertIn("Dispatch it to a worker", self.fire("touch g"))

    def test_a_general_purpose_call_is_warned_as_before(self):
        self.assertIn("Dispatch it to a worker", self.spawn(subagent_type="general-purpose"))
        self.assertNotIn("kind", self.log_lines()[0])

    def test_a_call_with_no_type_is_warned_as_before(self):
        self.assertIn("Dispatch it to a worker", self.spawn())

    def test_a_named_explore_call_is_still_a_teammate(self):
        self.assertIn("agent-teams teammate", self.spawn(subagent_type="Explore", name="scout"))
        self.assertNotIn("kind", self.log_lines()[0])


class AgentTeams(GuardCase):
    """A named Agent call in a boss starts an agent-teams teammate.

    With CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1 the harness launches it without
    asking: no pane, no stamp, invisible to `list --mine`, the pulse and the
    workers watch, and it dies with the boss. Rare and costly, so every one is
    named out loud; the power-of-two throttle is for the cheap, frequent kind.
    """

    def spawn(self, **extra):
        ti = {"description": "x", "prompt": "do the thing"}
        ti.update(extra)
        return self.fire(tool="Agent", tool_input=ti)

    def test_a_named_agent_call_is_called_a_teammate(self):
        said = self.spawn(name="reviewer")
        self.assertIn("agent-teams teammate", said)
        self.assertIn("reviewer", said)

    def test_it_speaks_off_the_power_of_two_counts(self):
        for i in range(4):
            self.fire("touch f%d" % i)
        self.assertIn("agent-teams teammate", self.spawn(name="fifth"),
                      "a teammate spawn on call 5 went unsaid")

    def test_every_spawn_speaks(self):
        for i in range(3):
            self.assertIn("agent-teams teammate", self.spawn(name="t%d" % i))

    def test_spawns_are_logged(self):
        self.spawn(name="reviewer")
        self.assertEqual([l["tool"] for l in self.log_lines()], ["Agent"])

    def test_an_unnamed_agent_call_is_counted_like_the_rest(self):
        self.assertIn("Dispatch it to a worker", self.spawn())
        self.assertIn("2nd", self.spawn())
        self.assertEqual(self.spawn(), "", "the 3rd ordinary call should be silent")

    def test_a_named_fork_or_isolated_call_is_not_a_teammate(self):
        """The harness runs these as subagents even with a name."""
        self.assertNotIn("agent-teams teammate",
                         self.spawn(name="f", subagent_type="fork"))
        self.assertNotIn("agent-teams teammate",
                         self.spawn(name="w", isolation="worktree"))

    def test_a_session_with_no_marker_is_left_alone(self):
        self.assertEqual(self.fire(tool="Agent", sid="not-a-boss",
                                   tool_input={"name": "x", "prompt": "y"}), "")


class QuestionsGoThroughTheConcierge(GuardCase):
    """An open AskUserQuestion stops the boss's turn. Measured 2026-11-04: in 420
    of 421 questions held over two minutes the boss did nothing until the owner
    answered, while 762 worker messages queued. With a concierge the question
    is held by another session and the boss keeps dispatching."""

    def setUp(self):
        super().setUp()
        self.kids = []
        self.bindir = self.cfg / "bin"
        self.bindir.mkdir()
        (self.bindir / "tmux").write_text(
            '#!/usr/bin/env bash\n[[ -f "$STUB_DIR/tmux-fails" ]] && exit 1\n'
            '[[ "$1" == list-panes ]] && cat "$STUB_DIR/panes"\nexit 0\n')
        os.chmod(self.bindir / "tmux", 0o755)
        (self.cfg / "sessions").mkdir()
        self.session(self.sid, "%1", "Petra")

    def tearDown(self):
        for k in self.kids:
            k.kill()
            k.wait()
        super().tearDown()

    def session(self, sid, pane, name):
        kid = subprocess.Popen(["sleep", "60"])
        self.kids.append(kid)
        stat = Path("/proc/%d/stat" % kid.pid).read_text()
        (self.cfg / "sessions" / ("%d.json" % kid.pid)).write_text(json.dumps(
            {"pid": kid.pid, "sessionId": sid, "name": name, "status": "idle",
             "startedAt": 1000, "tmux": "boss:@1.%s" % pane, "entrypoint": "sdk-cli",
             "cwd": str(self.cfg), "procStart": stat[stat.rindex(")") + 2:].split()[19]}))

    def panes(self, *rows):
        (self.cfg / "panes").write_text("".join(r + "\n" for r in rows))

    def ask(self, question="Which org?"):
        payload = {"session_id": self.sid, "hook_event_name": "PreToolUse",
                   "tool_name": "AskUserQuestion",
                   "tool_input": {"questions": [{"question": question}]}}
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.cfg), STUB_DIR=str(self.cfg),
                   PATH="%s:%s" % (self.bindir, os.environ["PATH"]))
        res = subprocess.run([sys.executable, str(GUARD)], input=json.dumps(payload),
                             capture_output=True, text=True, env=env, timeout=15)
        self.assertEqual(res.returncode, 0, res.stderr)
        out = res.stdout.strip()
        return json.loads(out)["hookSpecificOutput"] if out else {}

    BOSS = "%1\tboss:0.0\t%1\tclaude\t/w\t-\t-"

    def test_a_live_concierge_takes_the_question_away_from_the_boss(self):
        self.session("c-sid", "%6", "Odile")
        self.panes(self.BOSS, "%6\tboss:0.1\t%1\tclaude\t/w\tOdile\tconcierge")
        out = self.ask()
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertIn("Odile", out["permissionDecisionReason"])
        self.assertIn("SendMessage", out["permissionDecisionReason"])

    def test_the_refusal_carries_the_phrase_the_efficiency_measure_looks_for(self):
        # boss_efficiency_core drops a refused ask by this phrase; rewording the reason must fail here.
        import boss_efficiency_core
        self.session("c-sid", "%6", "Odile")
        self.panes(self.BOSS, "%6\tboss:0.1\t%1\tclaude\t/w\tOdile\tconcierge")
        self.assertIn(boss_efficiency_core.GUARD_REFUSAL, self.ask()["permissionDecisionReason"])

    def test_a_question_for_the_owners_consent_stays_with_the_boss(self):
        # A peer message is never consent, so an answer relayed by the concierge
        # cannot release a gated action. Only a question in the boss's own turn can.
        self.session("c-sid", "%6", "Odile")
        self.panes(self.BOSS, "%6\tboss:0.1\t%1\tclaude\t/w\tOdile\tconcierge")
        self.assertEqual(self.ask("CONSENT: delete the old key? It cannot be undone."), {})

    def test_no_concierge_the_boss_asks_itself(self):
        self.panes(self.BOSS)
        self.assertEqual(self.ask(), {})

    def test_a_concierge_that_died_never_silences_the_boss(self):
        self.panes(self.BOSS, "%6\tboss:0.1\t%1\tbash\t/w\tOdile\tconcierge")
        self.assertEqual(self.ask(), {})

    def test_tmux_that_does_not_answer_never_silences_the_boss(self):
        (self.cfg / "tmux-fails").touch()
        self.assertEqual(self.ask(), {})

    def test_a_session_that_is_no_boss_is_left_alone(self):
        self.session("c-sid", "%6", "Odile")
        self.panes(self.BOSS, "%6\tboss:0.1\t%1\tclaude\t/w\tOdile\tconcierge")
        (self.markers / self.sid).unlink()
        self.assertEqual(self.ask(), {})


class AskedCommandsNeedAPaste(GuardCase):
    """The owner, 2026-11-14: a command he must type is always a Paste on the boss's own card."""

    def go(self, tool, tool_input, sid=None):
        payload = {"session_id": sid or self.sid, "hook_event_name": "PreToolUse",
                   "tool_name": tool, "tool_input": tool_input}
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.cfg), HOME=str(self.cfg))
        res = subprocess.run([sys.executable, str(GUARD)], input=json.dumps(payload),
                             capture_output=True, text=True, env=env, timeout=15)
        self.assertEqual(res.returncode, 0, res.stderr)
        out = res.stdout.strip()
        return json.loads(out)["hookSpecificOutput"] if out else {}

    def ask(self, question, options=()):
        q = {"question": question, "options": [{"label": o} for o in options]}
        return self.go("AskUserQuestion", {"questions": [q]})

    def test_a_question_with_a_command_and_no_paste_is_denied(self):
        out = self.ask("Run it?", ["Yes: $ gh run cancel 12", "No"])
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertIn("paste create", out["permissionDecisionReason"])

    def test_a_command_in_the_question_text_is_denied_too(self):
        self.assertEqual(self.ask("Please type $ systemctl restart x")["permissionDecision"], "deny")

    def test_naming_the_paste_lets_it_through(self):
        self.assertEqual(self.ask("Run $ gh run cancel 12 (Paste: Cancel runs, on my card)"), {})

    def test_a_consent_question_needs_the_paste_as_well(self):
        out = self.ask("CONSENT: I will run the box write. Or you run $ ssh box 'rm x'?")
        self.assertEqual(out["permissionDecision"], "deny")

    def test_a_question_without_a_command_is_left_alone(self):
        self.assertEqual(self.ask("Costs $5 or $ 10 a month. Which?"), {})

    def test_an_ask_message_with_a_command_and_no_paste_is_denied(self):
        out = self.go("SendMessage", {"to": "Odile", "message": "ASK q7: Petra, boss of x: run $ git push?"})
        self.assertEqual(out["permissionDecision"], "deny")

    def test_an_ask_message_that_names_the_paste_passes(self):
        self.assertEqual(self.go("SendMessage", {"to": "Odile",
                                                 "message": "ASK q7: run $ git push? Paste: Push, on my card"}), {})

    def test_a_command_in_backticks_or_brackets_is_denied(self):
        for q in ("Run `$ gh run cancel 1`?", "Run ($ ls)?", 'Run "$ ls"?'):
            self.assertEqual(self.ask(q)["permissionDecision"], "deny", q)

    def test_the_header_and_an_option_description_are_read(self):
        q = {"question": "Which?", "header": "Pick", "options": [{"label": "A", "description": "you run $ make x"}]}
        self.assertEqual(self.go("AskUserQuestion", {"questions": [q]})["permissionDecision"], "deny")

    def test_an_ask_with_leading_space_is_read_and_lowercase_ask_is_not_an_ask(self):
        self.assertEqual(self.go("SendMessage", {"to": "O", "message": "  ASK q1: $ ls"})["permissionDecision"], "deny")
        self.assertEqual(self.go("SendMessage", {"to": "O", "message": "ask them: $ ls"}), {})

    def test_a_malformed_options_field_does_not_crash_the_guard(self):
        self.assertEqual(self.go("AskUserQuestion", {"questions": [{"question": "Which?", "options": 5}]}), {})

    def test_a_consent_question_names_its_paste_in_an_option(self):
        q = {"question": "CONSENT: run it? Or you run $ ssh box x", "options": [{"label": "Yes", "description": "Paste: Box write on my card"}]}
        self.assertEqual(self.go("AskUserQuestion", {"questions": [q]}), {})

    def test_other_messages_are_left_alone(self):
        self.assertEqual(self.go("SendMessage", {"to": "Odile", "message": "tell them $ ls is fine"}), {})

    def test_a_session_that_is_no_boss_is_left_alone(self):
        self.assertEqual(self.go("SendMessage", {"to": "x", "message": "ASK q1: $ ls"}, sid="other"), {})


class DispatchClearsPark(GuardCase):
    """A message from the boss to a parked worker is a dispatch: its park is dropped (ticket pulse-park/03)."""

    def setUp(self):
        super().setUp()
        import park
        self.park = park
        park.set_park("demo", "Ada", "ticket:12", cfg=self.cfg)
        park.set_park("demo", "Bea", "ticket:13", cfg=self.cfg)

    def send(self, to, message, tool="SendMessage"):
        payload = {"session_id": self.sid, "hook_event_name": "PreToolUse", "tool_name": tool,
                   "tool_input": {"to": to, "message": message}}
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.cfg), HOME=str(self.cfg))
        res = subprocess.run([sys.executable, str(GUARD)], input=json.dumps(payload),
                             capture_output=True, text=True, env=env, timeout=15)
        self.assertEqual(res.returncode, 0, res.stderr)
        return res.stdout.strip()

    def parked(self):
        return sorted(self.park.read_parks("demo", self.cfg))

    def test_a_message_to_the_parked_worker_drops_its_park_only(self):
        self.assertEqual(self.send("Ada", "Boss dispatch: ticket 12 is yours"), "")
        self.assertEqual(self.parked(), ["Bea"])

    def test_an_ask_to_the_concierge_drops_nothing(self):
        self.send("Ada", "ASK q7: Petra, boss of demo: which org?")
        self.assertEqual(self.parked(), ["Ada", "Bea"])

    def test_a_session_that_is_no_boss_drops_nothing(self):
        payload = {"session_id": "other", "hook_event_name": "PreToolUse", "tool_name": "SendMessage",
                   "tool_input": {"to": "Ada", "message": "go"}}
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.cfg), HOME=str(self.cfg))
        subprocess.run([sys.executable, str(GUARD)], input=json.dumps(payload), env=env,
                       capture_output=True, text=True, timeout=15)
        self.assertEqual(self.parked(), ["Ada", "Bea"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
