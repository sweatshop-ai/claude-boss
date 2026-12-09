# 01: The boss kills the pane when it retires a worker

**What to build:** retiring a worker leaves no bare shell behind. `retire` kills the pane by
default; `--keep` keeps it (today's behaviour). `restart`, which retires and relaunches Claude in
the same pane, keeps working exactly as now. The boss SKILL.md and the lifecycle usage line say
so. Decided with the owner on 2026-12-09 (session tidy grilling, Q8/Q14a): a boss keeps its own
panes tidy as part of its work, without anyone running `/tidy`.

Workers are background sessions by default since 0.39.9 (`spawn --pane` for a pane), so this
concerns pane workers and the boss's own tmux session.

**Blocked by:** None (can start immediately)

**Claimed by:** Ottilie 2026-12-09 16:31

**Status:** done

- [x] `retire <pane>` ends the Claude session and kills the pane; `retire <pane> --keep` ends it and keeps the pane — evidence: test_retire_kills_the_pane_by_default, test_retire_keep_ends_the_session_and_keeps_the_pane (PR 217, merge d0a5866)
- [x] `--kill` is still accepted (no caller breaks) and means the same as the new default — evidence: test_retire_kill_still_works_and_means_the_default
- [x] `restart <pane>` relaunches in the same pane, with role and autocompact carried over as today — evidence: test_a_restarted_worker_keeps_its_autocompact, test_restart_and_move_never_kill_the_pane
- [x] `--require-idle`, `--force` and the other-boss guard behave as before — evidence: test_a_refused_retire_kills_nothing; code untouched for the guard; test_boss_lifecycle full file 143 OK before the last test, class RestartKeepsName 26 OK on merged main
- [x] Tests cover retire (default and `--keep`) and restart — evidence: test_boss_lifecycle.py, run from my own worktree (HERE = .../worktrees/Ottilie/skills/boss); CI pytest green on d200bd4
- [x] Boss SKILL.md and the usage line updated — evidence: SKILL.md lines 263 and 272-276, usage line in boss-lifecycle.sh; test_skill_text 38 OK
