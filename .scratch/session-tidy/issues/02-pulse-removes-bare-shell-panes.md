# 02: The boss pulse removes bare-shell panes from its own tmux session

**What to build:** on every pulse the boss kills the panes in its **own** tmux session that run
only an idle shell (no child process) and hold no worker. A pane running anything else (ssh, an
editor, a script) and every other tmux session are never touched. Each kill is one line in the
pulse log. This cleans up panes a crash, a restore or an older retire left behind (the owner,
2026-12-09, Q14b). The boss never needs `/tidy` for its own panes.

**Blocked by:** 01: The boss kills the pane when it retires a worker

**Claimed by:** Ottilie 2026-12-09 16:51

**Status:** done

- [x] A bare-shell pane without a worker role in the boss's tmux session is killed on the next pulse — evidence: Hook.test_the_pulse_kills_a_bare_shell_and_logs_one_line, Sweep.test_a_bare_shell_in_the_own_session_is_killed; real throwaway tmux server killed the bare pane (PR 218, merge 98a63db)
- [x] A pane with any child process, or with a worker role, is kept — evidence: Sweep.test_a_shell_with_a_child_process_is_kept, test_a_pane_with_a_worker_role_is_kept, test_a_stamped_pane_is_kept_whoever_stamped_it (a `@boss_pane` stamp also keeps a pane: `retire --keep` leaves one bare on purpose); real tmux: a pane running `sleep` and a role pane kept
- [x] Panes of other tmux sessions are never read for killing — evidence: Sweep.test_another_session_is_never_listed_nor_killed (only `list-panes -s -t <own session id>`, `-a` asserted absent; the fake tmux script exits 9 on `-a`), Hook.test_another_session_is_untouched_and_never_listed; real tmux: the other session's pane kept
- [x] The boss's own pane is never killed — evidence: Sweep.test_the_boss_own_pane_is_never_killed_even_when_it_looks_bare; Hook.test_an_inherited_pane_the_registry_does_not_confirm_sweeps_nothing, test_no_tmux_pane_in_the_environment_means_no_sweep
- [x] Each kill writes one pulse-log line (pane, session, reason) — evidence: Hook.test_the_pulse_kills_a_bare_shell_and_logs_one_line asserts one `pane-killed` line with `pane=`, `session=`, `reason=` and the track in `<sid>.silence.log`
- [x] A failing kill never fails the hook — evidence: Sweep.test_a_failing_list_or_kill_never_raises, test_a_broken_adapter_never_raises; Hook.test_a_failing_kill_does_not_fail_the_hook, test_no_tmux_at_all_does_not_fail_the_hook
- [x] Tests cover kill, keep (child process), keep (worker role), other session untouched — evidence: test_pane_sweep.py (27 tests, run from my own worktree; the module printed its resolved path .../worktrees/session-tidy-02-pulse-bare-shells/skills/boss/pane_sweep.py); CI pytest green on a081a20 (run 48343722267)
