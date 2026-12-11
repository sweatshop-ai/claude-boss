# 08: Codex rechecks owed on the provisional reviews

**What to build:** Run the Codex rechecks that waited for the usage limit to reset: `boss_recheck.py --track session-tidy` for the merged PRs 217 and 218, and `/codex-review` on the `~/.claude` commits `296b597` (ticket 03) and `bbd5dac` (ticket 04). Findings become tickets.

**Blocked by:** None

**Status:** ready-for-agent

- [ ] `boss_recheck.py --track session-tidy --list` exits 0.
- [ ] Both `~/.claude` commits have a Codex round, and its findings are fixed or filed.
