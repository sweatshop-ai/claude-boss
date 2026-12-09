# 06: Pane sweep minor follow-ups

**What to build:** three minor findings left open on PR 218 (the pulse's bare-shell sweep, `skills/boss/pane_sweep.py`, ticket 02), found in the round 2 fallback review.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] The 60 s floor measures the shell's age, not how long it has been idle: a bare shell the owner opened and just finished a command in (no child, older than 60 s) is swept on the next Stop. Decide whether to read a pane's last activity (for example `#{pane_last_activity}` where tmux has it) and keep a pane active in the last minutes; the ticket 02 text accepts killing such a pane, so this may end as "accepted".
- [ ] `test_a_non_boss_session_sweeps_nothing` (test_pane_sweep.py) passes for the wrong reason: the other sid has no registry record, so the registry gate returns before `is_boss` is tested. Give it a record naming the pane, so only `is_boss` can stop the sweep.
- [ ] The fake `tmux` script of the hook tests always prints `0` for dead and `1` for linked sessions, so only the module-level `FakeTmux` covers those two rules. Let the hook-level fake take both from its state.

**Note (trade-off, ticket 02):** a pane stamped `@boss_pane` is never swept, whoever stamped it, because `retire --keep` leaves a claimed pane bare on purpose. Bare shells left by an older retire that still carry the stamp are therefore not cleaned either. Cleaning them needs a way to tell them from a `--keep` pane (for example a mark `retire --keep` sets, or the ledger), which is why this is left open.
