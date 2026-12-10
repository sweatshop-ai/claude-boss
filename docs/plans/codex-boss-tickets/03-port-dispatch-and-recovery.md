# 03: Port dispatch and recovery

**Status:** open

**Blocked by:** 01, 02

Connect the track store and ticket frontier to the Codex worker lifecycle. Cover dry-run handoff, local and GitHub ticket graphs, branch/worktree isolation, ownership, naming, claim, status, messaging, handoff, park, restart and wrap-up. After restart reconcile thread, worktree and ticket before dispatch. Two bosses competing for one ticket must yield one claim.
