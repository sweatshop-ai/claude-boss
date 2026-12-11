# 51: Codex recheck of PRs 157, 158 and 160

**What to build:** the three PRs were merged on a provisional GO while Codex was unavailable. `boss_recheck.py --list --track token-review --repo sweatshop-ai/claude-boss` still lists all three (exit 1). Run the recheck from a fresh worktree off main; findings become tickets, no revert.

**Blocked by:** None

**Status:** ready-for-agent

- [ ] `boss_recheck.py --list` for the track exits 0
- [ ] Every serious finding has a ticket
