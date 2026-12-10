# 01: Prove the worker lifecycle

**Status:** open

**Blocked by:**

On an isolated local track, start an independent Codex thread in a worktree, record its UUID, send a ticket, observe acknowledgment, stop the coordinator, resume it and collect the worker’s result. Exercise a background worker and an inspectable tmux worker. Record supported client versions, hook payloads, usage signals and recovery behavior.

## Initial probe

Codex CLI 0.172.0 returned a thread UUID from a private stdio app-server with an isolated Codex home. After a forced server exit before the first turn, a second server using the same home returned “no rollout found” on resume. This covers the pre-dispatch crash window. Next exercise disconnecting only the coordinator after a worker acknowledges a real assignment, then recover the result by UUID. Record how to reconcile an assignment that was queued but never acknowledged.
