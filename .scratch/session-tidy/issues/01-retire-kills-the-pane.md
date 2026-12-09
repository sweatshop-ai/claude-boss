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

**Status:** in-progress

- [ ] `retire <pane>` ends the Claude session and kills the pane; `retire <pane> --keep` ends it and keeps the pane
- [ ] `--kill` is still accepted (no caller breaks) and means the same as the new default
- [ ] `restart <pane>` relaunches in the same pane, with role and autocompact carried over as today
- [ ] `--require-idle`, `--force` and the other-boss guard behave as before
- [ ] Tests cover retire (default and `--keep`) and restart
- [ ] Boss SKILL.md and the usage line updated
