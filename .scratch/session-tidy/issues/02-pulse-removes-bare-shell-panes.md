# 02: The boss pulse removes bare-shell panes from its own tmux session

**What to build:** on every pulse the boss kills the panes in its **own** tmux session that run
only an idle shell (no child process) and hold no worker. A pane running anything else (ssh, an
editor, a script) and every other tmux session are never touched. Each kill is one line in the
pulse log. This cleans up panes a crash, a restore or an older retire left behind (the owner,
2026-12-09, Q14b). The boss never needs `/tidy` for its own panes.

**Blocked by:** 01: The boss kills the pane when it retires a worker

**Claimed by:** Ottilie 2026-12-09 16:51

**Status:** in-progress

- [ ] A bare-shell pane without a worker role in the boss's tmux session is killed on the next pulse
- [ ] A pane with any child process, or with a worker role, is kept
- [ ] Panes of other tmux sessions are never read for killing
- [ ] The boss's own pane is never killed
- [ ] Each kill writes one pulse-log line (pane, session, reason)
- [ ] A failing kill never fails the hook
- [ ] Tests cover kill, keep (child process), keep (worker role), other session untouched
