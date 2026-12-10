# Codex Boss with Claude reviews

**Proposed design, 2 December 2026.** Ship a sibling plugin named `codex-boss` from this repository. A Codex boss coordinates, independent Codex sessions implement one ticket each, and a fresh read-only Claude Code process reviews their work. Keep one implementation of the ticket, escalation and merge rules. Give each plugin its own entry points, runtime state and reviewer policy.

## What already exists

The baseline is Claude Boss at commit `a7d2f8e`. Its working contract is in `skills/boss/SKILL.md`, `CONTEXT.md`, the commands and their tests. The installed personal Codex Boss skill already covers explicit activation, delegation, worktrees and status. It uses conversation-scoped workers and points independent sessions to the team skill. Package the useful conventions with their dependencies so a clean install works without Thierry’s personal skills.

The repository already builds fenced review briefs, launches restricted Claude reviewers, stores rounds, rechecks moving PRs and gates merges on CI. Today even a direct Opus review is provisional. The main changes are who owns a durable worker and whose verdict qualifies as primary evidence.

## Implementation order

| Ticket | Work and completion check | Depends on |
|---|---|---|
| 1. Prove the worker lifecycle | On an isolated local track, start an independent Codex thread in a worktree, record its UUID, send a ticket, observe acknowledgment, stop the coordinator, resume it and collect the worker’s result. Exercise a background worker and an inspectable tmux worker. Record supported client versions, hook payloads, usage signals and recovery behavior. | — |
| 2. Package both hosts | Give Codex its own plugin manifest, Boss, Team and Hand to Boss skills, startup command and installer. Inventory each existing command, hook, routine and optional integration against a parity test. Parameterize state paths and service names where needed. Install both plugins in a clean profile and run identically named tracks side by side. | 1 |
| 3. Port dispatch and recovery | Connect the track store and ticket frontier to the Codex worker lifecycle. Cover dry-run handoff, local and GitHub ticket graphs, branch/worktree isolation, ownership, naming, claim, status, messaging, handoff, park, restart and wrap-up. After restart reconcile thread, worktree and ticket before dispatch. Two bosses competing for one ticket must yield one claim. | 1, 2 |
| 4. Make Claude the primary reviewer | Implement the review policy described below for PRs, objective review, premortems and guarded command review. Run both hosts’ review and merge test suites against the same fixtures, including old rounds and a head change during review. | 2 |
| 5. Restore unattended operation | Map the guard, stop pulse, compact/restore and reap behaviors to verified Codex events. Where a hook is unavailable, name its replacement in the parity matrix and exercise it. Port the escalation ladder, worker watchdog, efficiency report and goal graph. Cover FleetView cards, command pastes, optional alerts, optional board reporting, memory floor and context/cost flags. Attribute Codex usage from observed events and mark unavailable measures explicitly. | 1, 2, 3 |
| 6. Run the release rehearsal | Install from the built package in a clean profile. Hand over a graph with two independent tickets and a third blocked on both. Interrupt the boss, answer an owner card, force a Claude finding, fix it, re-review and merge a green disposable PR. Verify the dependent ticket starts once, workers close, and the final report reconciles every ticket. Upgrade and uninstall with both hosts installed and verify tracker history and the other host’s timers survive. | 3, 4, 5 |

## Worker transport

Start with the local Codex app-server protocol for thread creation, resume, turn events and status. The installed Codex CLI (0.172.0) also exposes `codex queue --thread <uuid> --message <text> --resume`. Its help explicitly says resume can fail while the command succeeds. Persist “queued” separately from “acknowledged” and tie the acknowledgment to the ticket and exact thread. Test loss of the server between send and receipt. Select the transport after ticket 1 and use the same ownership checks for background and pane workers. Conversation subagents can serve short bursts inside a worker.

Persist track, ticket, thread UUID, worktree, branch and last acknowledged assignment. Recover pending work from disk on startup. Reuse tracker, objective, frontier and locking code where their formats fit. Adapt Claude-specific registry, transcript and pane discovery at the runtime boundary. A card answer settles a choice. Existing command authorization and deployment controls still govern the action.

## Review and merge contract

Use the restricted Claude launch in `reviewer_chain.py` and `boss_review.py` as the starting point. Verify its effective model, tools and MCP configuration on the supported Claude CLI. Keep review input scoped to the task, diff and the checkout needed to inspect it. The boss owns posting findings and performing an authorized merge.

Record the host’s review policy, reviewer, model, review role, head/base, verdict and findings with the round. For Codex Boss a successful primary Claude review satisfies the normal review requirement. Decode historical Claude Boss rounds with their original meanings. Keep provisional reviews, explicit waivers, round limits and deployment restrictions distinct in the merge decision. Reviewers cannot change authorization. Preserve CI requirements and the existing documented exceptions for limited changes after review.

A Claude NO-GO returns findings to the worker. A fix pass checks the new head against the prior findings. A missing binary, authentication failure, timeout or malformed response records an unsuccessful attempt and leaves the review pending. Preserve the existing owner-controlled exception paths and surface the outage in the tracker. Use the existing verdict vocabulary for each caller, including risk lists for premortems. Test retries, duplicate responses and concurrent reviews against the same PR.

## First milestone

Demonstrate one ticket surviving a coordinator restart and receiving a Claude verdict tied to its exact commit. That proves the two new dependencies before investing in the full timer, dashboard and reporting port. Full parity requires the two-host regression suite and the release rehearsal above.

Implementation references in this checkout include `hooks/hooks.json`, `skills/boss/boss_store.py`, `skills/boss/fleet.py`, `skills/boss/boss_review.py`, `skills/boss/boss_merge.py`, `skills/boss/boss_recheck.py`, `skills/hand-to-boss/frontier.py` and `systemd/`. The installed CLI help and the [Codex app-server reference](https://developers.openai.com/codex/app-server/) describe the transport candidates. Live restart, delivery, hook and coexistence behavior are acceptance tests for this plan.
