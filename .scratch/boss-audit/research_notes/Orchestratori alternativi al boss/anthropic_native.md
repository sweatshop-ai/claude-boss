# What Anthropic's Claude Code offers natively for multi-session orchestration (November 2026), and how much of the boss it replaces

Evidence labels used below. All sources fetched 2026-11-04.

- **[Doc]**: current Anthropic documentation. It states what Anthropic says the product does. The pages carry no date, so read them as "as of 2026-11-04". Nothing was run or tested for these notes.
- **[Changelog]**: Anthropic's CHANGELOG.md. It has no dates. Dates given come from GitHub release tags. Latest release is v2.1.318, published 2026-11-04; this laptop runs 2.1.311 (`claude --version`).
- **[Anthropic-measured]**: figures Anthropic published about its own runs, not replicated by anyone here.
- **[Community]**: GitHub issue reports, not confirmed by Anthropic.
- **[OLD]**: source older than 6 months (before 2026-05-04), potentially outdated.

Fetch caveat: the first part of the sub-agents and agent-view pages, the changelog scan's first pass, and the five Anthropic blog posts were read through WebFetch's summarising model, so their quotes are paraphrase-grade. The agent-teams, cross-session, workflows, goal, agents, costs and What's new pages came back verbatim; the Projects, scheduled-tasks, multi-agent, pricing and Remote Control pages were read verbatim by excerpt.

## Agent Teams: status, durability, visibility, task list, dependencies, limits, known issues

### Takeaway
Agent Teams are still experimental and off by default in November 2026. A team lives and dies with one interactive lead session, has no worktree isolation and cannot run headless, so it does not replace the boss for a day-long ticket graph.

### Cited Findings
**Status**
- Experimental, disabled by default, enabled with `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`; the docs warn of "known limitations around session resumption, task coordination, and shutdown behavior" [Doc] — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- The comparison page repeats "Experimental and disabled by default" [Doc] — [Run agents in parallel](https://code.claude.com/docs/en/agents)
- `TeamCreate` and `TeamDelete` were removed in 2.1.178 (2026-06-15): with the flag on, every session has one implicit team [Changelog] — [CHANGELOG](https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md)
- With the flag on, a subagent Claude names launches as a teammate without asking, so teams form unasked. Passing `isolation` on the Agent call prevents it; `isolation` in frontmatter does not [Doc] — [Agent teams](https://code.claude.com/docs/en/agent-teams); [Subagents](https://code.claude.com/docs/en/sub-agents)

**Durability**
- `/resume` and `/rewind` do not restore in-process teammates; after a resume the lead can message teammates that no longer exist, and the fix is to spawn new ones [Doc] — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- "A teammate's background work can't outlive the lead's process", which is why in-process teammates cannot run background subagents [Doc] — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- The lead is fixed for its lifetime: no promotion, no leadership transfer. One team per session, not shareable across sessions, no nesting [Doc] — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- A team "ends with that task", in Anthropic's own contrast with Projects [Doc] — [Projects](https://code.claude.com/docs/en/claude-projects)
- The team config directory is deleted when the session ends; the task list in `~/.claude/tasks/{team-name}/` stays on disk until `cleanupPeriodDays` [Doc] — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Within a live session, messaging a stopped in-process teammate brings it back with its saved conversation; this does not apply after a session resume [Doc] — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Spawning needs an interactive session: under `claude -p` and the Agent SDK no teammates spawn [Doc] — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Docs tension: the workflows comparison table says of agent teams "Interruption: Teammates keep running", while the teams page says their background work cannot outlive the lead's process [Doc] — [Workflows](https://code.claude.com/docs/en/workflows); [Agent teams](https://code.claude.com/docs/en/agent-teams)

**Visibility**
- Default display is in-process: an agent panel under the prompt, arrow keys and Enter to view and message, Ctrl+T for the task list. `teammateMode: tmux/auto/iterm2` gives split panes [Doc] — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Teammates are not separate rows in `claude agents` [Doc] — [Agent view](https://code.claude.com/docs/en/agent-view)

**Task list and dependencies**
- Three states (pending, in progress, completed). Tasks can depend on other tasks and show as blocked; teammates do not self-claim a blocked task; completion unblocks dependents automatically; claiming uses file locking [Doc] — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Hooks: `TeammateIdle`, `TaskCreated`, `TaskCompleted`, each able to exit 2 to send feedback and block [Doc] — [Agent teams](https://code.claude.com/docs/en/agent-teams)

**Limits and isolation**
- No hard teammate limit; recommended 3-5, and "if you have 15 independent tasks, 3 teammates is a good starting point" [Doc] — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- "Agent teams don't isolate teammates in worktrees"; the advice is to partition files per teammate [Doc] — [Run agents in parallel](https://code.claude.com/docs/en/agents)
- No per-teammate permission mode at spawn; teammate permission prompts surface in the lead [Doc] — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Docs warn against unattended use: "Letting a team run unattended for too long increases the risk of wasted effort"; the lead can also decide the team is finished before all tasks are complete [Doc] — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Cost: "approximately 7x more tokens than standard sessions when teammates run in plan mode" (undated, method not given) [Doc] — [Costs](https://code.claude.com/docs/en/costs)

**Known issues**
- Documented: task status can lag and block dependents; teammates sometimes fail to mark tasks completed; shutdown can be slow [Doc] — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Issue #23620, "Agent team lost when lead's context gets compacted during long session": open since 2026-02-06, last updated 2026-11-03. The reported run was 16 content pages; the lead lost all awareness of the team after compaction [Community, opened OLD, still open] — [#23620](https://github.com/anthropics/claude-code/issues/23620)
- Issue #76844, task list not restored on `--resume`: open since 2026-07-12, last updated 2026-11-01 [Community] — [#76844](https://github.com/anthropics/claude-code/issues/76844). 2.1.311 lists a fix for "agent teams sessions showing an empty task list when coming back with `--resume`... including after `/clear` or a crash" [Changelog] — [CHANGELOG](https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md). Whether #76844 is resolved by that fix is unverified.
- Issue #23669, per-teammate working directory, CLAUDE.md and MCP config: open since 2026-02-06, 32 upvotes [Community] — [#23669](https://github.com/anthropics/claude-code/issues/23669)
- 73 changelog lines mention teams or teammates, including recent reliability fixes: shutdown approval exiting the whole CLI (2.1.304), a crash loop on a malformed mailbox message (2.1.207), `SendMessage` reporting success on a failed inbox write (2.1.224), a teammate's final answer not reaching the lead (2.1.251), late messages re-creating deleted inboxes (2.1.317) [Changelog] — [CHANGELOG](https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md)

### Inferences
- A tmux-pane boss worker survives the coordinator dying because it is an independent session. An in-process teammate does not. That is the architectural difference that matters.
- The "teammates keep running" table cell and the "can't outlive the lead's process" limitation are compatible if the first means interrupting the lead's turn and the second means killing its process. The docs do not spell this out.
- Three-teammate guidance against the boss's 12 workers, plus no worktrees, puts Teams in a different class of job: Anthropic positions it for research, review and bounded features.

### Gaps
- I don't know whether a split-pane (tmux) teammate keeps working if the lead's process dies. The limitation is worded for in-process teammates, and the troubleshooting section only says tmux sessions can persist as orphans. A kill test would settle it; none was run.
- Launch date: only third-party guides give 2026-02-05 with Opus 4.6; no Anthropic source was fetched for it.
- No Anthropic statement on when, or whether, Teams leave experimental status.

## Subagents, background agents, worktrees, `claude agents`, Remote Control, cloud sessions, /schedule, Workflows, Agent SDK, Managed Agents: which can run a day-long ticket graph unattended?

### Takeaway
None of them holds a persistent, multi-session ticket dependency graph as a product feature. The closest native pieces are Projects (a cloud coordinator with no documented dependencies, public beta) and agent view plus cross-session messaging (local plumbing, research preview), with Workflows able to encode a graph as a script inside one session.

### Cited Findings
**Overview: Anthropic's own comparison lists five ways: subagents, agent view, agent teams, Projects, dynamic workflows** [Doc] — [Run agents in parallel](https://code.claude.com/docs/en/agents)
- "In every approach the workers are Claude sessions. To involve a different tool, expose it to Claude as an MCP server" [Doc] — [Run agents in parallel](https://code.claude.com/docs/en/agents)

**Subagents and background subagents**
- Background by default since Week 27 (June 29 – July 3, 2026) [Doc] — [What's new](https://code.claude.com/docs/en/whats-new/index)
- Up to 20 concurrent by default (`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`), no limit on total; nesting 3 layers by default [Doc] — [Subagents](https://code.claude.com/docs/en/sub-agents). Week 24 (June 2026) said five levels for background chains, so the current page supersedes it — [What's new](https://code.claude.com/docs/en/whats-new/index)
- `isolation: worktree` gives a temporary worktree, branched from the default branch rather than the parent's HEAD, with guards refusing commands that reach the main checkout [Doc] — [Subagents](https://code.claude.com/docs/en/sub-agents)
- `AskUserQuestion`, `Workflow`, `ScheduleWakeup` and plan-mode tools are removed from every subagent. Background subagents get a fixed reduced tool list plus MCP [Doc] — [Subagents](https://code.claude.com/docs/en/sub-agents)
- Resume via `SendMessage` keeps full history; transcripts persist within their session; the exit handoff lets background subagents resume from transcript on next wake (2.1.198) [Doc] — [Subagents](https://code.claude.com/docs/en/sub-agents); [Agent view](https://code.claude.com/docs/en/agent-view)
- All subagents live inside one parent session; `/batch` packages 5-30 worktree subagents for one large change [Doc] — [Run agents in parallel](https://code.claude.com/docs/en/agents)

**Agent view (`claude agents`, `claude --bg`), the nearest native replacement for tmux lifecycle**
- Research preview, introduced in v2.1.139 (2026-05-11) [Doc] — [Agent view](https://code.claude.com/docs/en/agent-view)
- A supervisor runs each background session as its own process; it restarts unexpected exits, migrates idle sessions on auto-update, and stops idle unattached ones after about an hour while keeping the conversation on disk [Doc] — [Agent view](https://code.claude.com/docs/en/agent-view)
- Survives terminal close and sleep. Does not survive machine shutdown: sessions stop and show Failed (last progress within 48 h) or Stopped. If the supervisor itself stops on macOS/Linux, sessions stop unless a new one connects within about a minute (2.1.295 changed this) [Doc] — [Agent view](https://code.claude.com/docs/en/agent-view)
- Scriptable: `claude --bg --name`, `claude --resume <id> --bg`, `claude attach`, `claude logs`, `claude stop`, `claude respawn [--all]`, `claude rm`, `claude agents --json --all` with `state`, `status`, `waitingFor` [Doc] — [Agent view](https://code.claude.com/docs/en/agent-view)
- Dispatched sessions move into a worktree under `.claude/worktrees/` before editing and are told to commit, push and open a draft PR, never to push to `main`/`master`, force-push or merge [Doc] — [Agent view](https://code.claude.com/docs/en/agent-view)
- A `Notification` hook fires with `agent_needs_input` or `agent_completed` (2.1.198) [Doc] — [Agent view](https://code.claude.com/docs/en/agent-view)
- Agent view has no task graph: "you still start each one and give it its task yourself" [Doc] — [Projects](https://code.claude.com/docs/en/claude-projects)
- "Running ten agents in parallel uses quota roughly ten times as fast" [Doc] — [Agent view](https://code.claude.com/docs/en/agent-view)

**Cross-session messaging (`ListAgents`/`SendMessage`), what the boss already uses**
- On by default from v2.1.224 (2026-08-07), no experimental flag. Delivered between tool calls, or as a new turn when idle, over a per-session Unix socket on the same machine [Doc] — [Cross-session messaging](https://code.claude.com/docs/en/cross-session-messaging)
- `notify_when_idle` gives one notice when a session next goes idle or exits (v2.1.236): main conversation only, same machine only, dropped after 12 hours [Doc] — [Cross-session messaging](https://code.claude.com/docs/en/cross-session-messaging)
- Limits: about 1M characters per message, bursts refused at the sender, at most 50 queued, at most 100 held; plain text only [Doc] — [Cross-session messaging](https://code.claude.com/docs/en/cross-session-messaging)
- Default inbound rule: a bypass-permissions receiver holds messages from non-bypass senders, and a prompting receiver holds messages from bypass senders. `crossSessionInbound: accept` overrides it for unattended `-p` workers [Doc] — [Cross-session messaging](https://code.claude.com/docs/en/cross-session-messaging)
- A peer message is never the human's consent, cannot approve a prompt and cannot change configuration [Doc] — [Cross-session messaging](https://code.claude.com/docs/en/cross-session-messaging)
- Each message delivered to an idle session is a new turn that sends the full context [Doc] — [Costs](https://code.claude.com/docs/en/costs)
- Issue #76727 asks for first-party coordination of independently launched sessions, reporting 15-20 concurrent sessions on one machine: open, last updated 2026-11-02 [Community, n=1 by its author's own statement] — [#76727](https://github.com/anthropics/claude-code/issues/76727)

**Dynamic workflows (`Workflow` tool, `ultracode`)**
- Available on all paid plans and API; introduced Week 22 (May 25-29, 2026). No preview label on the page [Doc] — [Workflows](https://code.claude.com/docs/en/workflows); [What's new](https://code.claude.com/docs/en/whats-new/index)
- A JavaScript script holds the plan with `agent()`, `pipeline()`, `parallel()`, `phase()`. Up to 16 concurrent agents by default (configurable 1-256 from v2.1.269), 1,000 agents per run, 4,096 items per call [Doc] — [Workflows](https://code.claude.com/docs/en/workflows)
- "No mid-run user input"; a run pauses only for agent permission prompts and usage-limit waits. "For sign-off between stages, run each stage as its own workflow" [Doc] — [Workflows](https://code.claude.com/docs/en/workflows)
- Resumable "in the same session" by replay in start order: completed agents return saved results, but a failed agent and everything the script starts after it run again, even completed ones [Doc] — [Workflows](https://code.claude.com/docs/en/workflows)
- A run does not continue on its own after you background or exit the session; Claude must relaunch it. In a fresh session it starts over [Doc] — [Workflows](https://code.claude.com/docs/en/workflows)
- The usage-limit pause holds only for interactive subscription sessions, within 24 h, twice per run. It does not hold in `-p`, the SDK, background sessions, Remote Control or teammate sessions; there the agent fails [Doc] — [Workflows](https://code.claude.com/docs/en/workflows)
- Stalled agents restart up to 5 times without the prior transcript; files already changed stay changed [Doc] — [Workflows](https://code.claude.com/docs/en/workflows)
- Resume fixes landed recently: 2.1.305 and 2.1.318 both fix finished agents being re-run on resume [Changelog] — [CHANGELOG](https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md)

**Projects (claude.ai/code, desktop, mobile), the closest thing to a native "boss"**
- Public beta on Pro, Max and Ultra, rolling out gradually, with a waitlist; not on Team or Enterprise [Doc] — [Projects](https://code.claude.com/docs/en/claude-projects)
- One ongoing conversation in which Claude starts a parallel thread per task; each thread is a cloud session on its own branch and PR, and keeps going with the laptop closed. Pitched at "many tasks over days or weeks" [Doc] — [Projects](https://code.claude.com/docs/en/claude-projects); [Run agents in parallel](https://code.claude.com/docs/en/agents)
- Overview pane groups threads: Ready for review, Waiting on you, Working, Idle. Desktop notifications when a thread errors or needs input [Doc] — [Projects](https://code.claude.com/docs/en/claude-projects)
- Idle threads wake on CI failure or review comments on their PR. Threads hitting the plan limit wait and continue on reset [Doc] — [Projects](https://code.claude.com/docs/en/claude-projects)
- 500 new threads per day is the enforced limit. A concurrency request such as "at most two threads" is a preference, not a cap [Doc] — [Projects](https://code.claude.com/docs/en/claude-projects)
- Not in the terminal CLI, VS Code or JetBrains; not on Bedrock, Vertex or Foundry. GitHub.com only for code [Doc] — [Projects](https://code.claude.com/docs/en/claude-projects)
- Cloud threads pick up nothing from the local Claude Code setup, do not read `.claude/settings.json` permission rules, and do not run its hooks. An approval prompt waits inside the thread; telling the coordinator to go ahead does not reach it [Doc] — [Projects](https://code.claude.com/docs/en/claude-projects)
- A sandbox that cannot resume restarts from a fresh clone, so uncommitted changes can be lost [Doc] — [Projects](https://code.claude.com/docs/en/claude-projects)
- Threads can run locally through Remote Control, with local hooks and settings, only while that computer is awake [Doc] — [Projects](https://code.claude.com/docs/en/claude-projects)

**Remote Control**
- Requires a subscription plan, not an API key. The local process must keep running. Server mode has `--spawn worktree` and `--capacity` (default 32). In an extended network outage server mode exits after about 10 minutes [Doc] — [Remote Control](https://code.claude.com/docs/en/remote-control)
- It is an access surface onto local sessions, not a coordinator; a crashed served session returns when messaged (v2.1.238) [Doc] — [Remote Control](https://code.claude.com/docs/en/remote-control)

**Cloud scheduled tasks (`/schedule`, formerly routines)**
- Research preview. Triggers: schedule, API POST, GitHub event. Cron more often than hourly is rejected. Limits: 100 scheduled runs per hour per account, 30 fires per hour per task [Doc] — [Scheduled tasks](https://code.claude.com/docs/en/routines)
- Runs on Anthropic cloud or a self-hosted environment, starts in auto mode, pushes to `claude/` branches by default. Repeated auto-mode blocks raise a prompt that waits until answered [Doc] — [Scheduled tasks](https://code.claude.com/docs/en/routines)
- Self-hosted environments are public beta on Team and Enterprise (Week 32, August 2026) [Doc] — [What's new](https://code.claude.com/docs/en/whats-new/index)

**`/goal`**
- A session-scoped prompt Stop hook: a small model reads the conversation after each turn and returns met, not met or impossible. It does not run tools or read files, works with `-p`, restores on resume, and pauses on rate or usage limits [Doc] — [Goal](https://code.claude.com/docs/en/goal)

**Claude Agent SDK**
- No teammates under the SDK; workflows are available but with no usage-limit pause, and the `ultracode` keyword needs input stamped as human [Doc] — [Agent teams](https://code.claude.com/docs/en/agent-teams); [Workflows](https://code.claude.com/docs/en/workflows)

**Claude Managed Agents (API)**
- Beta (`managed-agents-2026-04-01`), API key required, sessions stored server-side, not eligible for ZDR or HIPAA [Doc] — [Managed Agents](https://platform.claude.com/docs/en/managed-agents/overview)
- `multiagent_20261001` offers subagents, dynamic workflows and an advisor. One level of delegation only, up to 20 listed agents per list. All agents share one sandbox, filesystem and vault credentials, each in its own session thread [Doc] — [Multiagent orchestration](https://platform.claude.com/docs/en/managed-agents/multiagent-orchestration)
- Claude Code's `/claude-api` skill moved to `multiagent_20261001` in place of `coordinator` in 2.1.309 [Changelog] — [CHANGELOG](https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md)
- Billed tokens plus $0.08 per session-hour of `running` time [Doc] — [Pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- A harness crash loses nothing: the session log lives outside the harness and a new one resumes via `wake(sessionId)` and `getSession(id)` [Anthropic, 2026-04-08, OLD] — [Scaling Managed Agents](https://www.anthropic.com/engineering/managed-agents)

### Inferences

| Option | Can it run a day-long ticket graph unattended? | Why |
|---|---|---|
| Agent Teams | No | Dies with the interactive lead, no worktrees, advised against unattended use |
| Subagents | Only for what fits one parent session | The parent is a single point of failure, and subagents cannot ask the human |
| Agent view + cross-session messaging | Yes as plumbing, with an external brain | Gives processes, worktrees, state JSON and messages; holds no graph; stops at reboot |
| Dynamic workflows | Partly, for a graph with no human decisions | A script can encode dependencies, but it is bound to one session, reruns everything after a failure, and takes no input mid-run |
| Projects | Closest as a product, but no dependency model is documented | Off-terminal, GitHub-only, and cloud threads skip local hooks, rules and machines |
| Scheduled tasks | Only as a pulse | Hourly at best; no coordination between runs |
| Remote Control | No | Access surface only |
| Agent SDK | Build-your-own | It is a toolkit, so you would be writing an orchestrator again |
| Managed Agents | Build-your-own on the API | Durable sessions, but one delegation level, shared sandbox, per-token billing |

- Workflows hit a specific wall for the boss's setup: running them inside background sessions loses the usage-limit pause, so a limit fails those agents rather than waiting.
- The boss's local dependencies (Tailscale fleet, t-compute, local checkouts) point away from cloud threads. Anthropic itself says work where every task needs your machine belongs in local sessions or agent view, not Projects.

### Gaps
- Projects: my search of the page for dependency or ordering between threads found nothing, so no native dependency feature is documented. Whether the coordinator sequences tasks in practice from its own judgment was not tested.
- Whether Thierry's account has Projects enabled was not checked; it requires looking at the claude.ai/code sidebar.
- Agent view has no documented session cap that I found; 12 concurrent `--bg` sessions was not load-tested here.
- `claude agents` under a systemd-managed supervisor across reboots: no documentation found. `claude respawn --all` exists, but its behaviour after a reboot was not tested.
- Agent SDK session and hosting pages were not read beyond the index; SDK coverage above is limited to what the Teams and Workflows pages state.

## What Anthropic has published on running long-running agents, measured overhead and token multipliers

### Takeaway
Anthropic's published guidance matches much of the boss's design (fresh sessions, progress files, git as state, an independent evaluator), and also warns that orchestration layers go stale as models improve. Its token multipliers range from 3-10x to 15x, and its most ambitious parallel run used no orchestrator at all.

### Cited Findings
- **Effective harnesses for long-running agents** (2025-11-26) [OLD]: an initializer session plus coding sessions, a progress file plus git history, a JSON feature list where agents change only a status field, one feature per session, clean state at session end, end-to-end verification. Open question: single general agent versus specialised ones — [Anthropic](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)
- **Harness design for long-running apps** (2026-03-24) [OLD]: planner, generator, evaluator. Solo 20 minutes, $9; full harness 6 hours, $200 (over 20x); an updated Opus 4.6 harness 3 h 50 min, $124.70 [Anthropic-measured]. Context resets became unnecessary from Opus 4.5, sprints unnecessary from Opus 4.6; planner and evaluator stayed. "Every component in a harness encodes an assumption about what the model can't do on its own" — [Anthropic](https://www.anthropic.com/engineering/harness-design-long-running-apps)
- **Building a C compiler with parallel Claudes** (2026-02-05) [OLD]: 16 agents, nearly 2,000 sessions over two weeks, about 2 billion input and 140 million output tokens, just under $20,000 [Anthropic-measured]. A bash loop with a fresh session each time, Docker per agent, a bare git upstream, lock files in `current_tasks/`. "I don't use an orchestration agent." Parallelism stalled when all 16 hit the same Linux kernel bug — [Anthropic](https://www.anthropic.com/engineering/building-c-compiler)
- **Scaling Managed Agents** (2026-04-08) [OLD]: session (append-only log), harness and sandbox are separated, so a harness crash loses nothing. Time-to-first-token p50 down about 60%, p95 over 90% after decoupling [Anthropic-measured] — [Anthropic](https://www.anthropic.com/engineering/managed-agents)
- **Multi-agent research system** (2025-06-13) [OLD]: agents use about 4x the tokens of chat and multi-agent about 15x; 90.2% better than single-agent on an internal research eval; up to 90% less research time from parallelism [Anthropic-measured]. Says most coding tasks have fewer truly parallelisable steps than research; durable execution, checkpoints and saving the plan to memory are required for long runs — [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system)
- **Building multi-agent systems: when and how** (2026-01-23) [OLD]: "typically use 3-10x more tokens than single-agent approaches". Argues for a context-centric split rather than by role: in one experiment role-based subagents spent more tokens on coordination than on work. Names a blackbox verification agent as a good boundary, and warns of the "early victory problem" — [Claude blog](https://claude.com/blog/building-multi-agent-systems-when-and-how-to-use-them)
- Current product figures: about 7x for Teams in plan mode; "ten agents... roughly ten times" for agent view; a `Large workflow` warning above 25 agents or 1.5M projected tokens [Doc] — [Costs](https://code.claude.com/docs/en/costs); [Agent view](https://code.claude.com/docs/en/agent-view); [Workflows](https://code.claude.com/docs/en/workflows)

### Inferences
- Supported by this guidance: one ticket per fresh session, on-disk state, git as the coordination medium, an independent reviewer. Codex as reviewer matches the verification boundary, with the added cross-vendor independence no Anthropic source addresses.
- Challenged by it: fresh-session-per-ticket as a defence against context loss was one of the assumptions Anthropic removed as models improved (though in that post for a single continuous build, not a ticket graph), and a coordinator agent was unnecessary in the compiler run because tasks were self-selected. That run also had a near-perfect test oracle and two weeks of $20,000, so it is not evidence for ordinary product tickets.
- These multipliers measure different baselines (chat, single agent, standard session) on different workloads, so they cannot be added or compared directly. None measures a boss-shaped system. The boss's own overhead needs measuring from its own transcripts.

### Gaps
- No Anthropic measurement found of coordinator overhead for a boss-shaped system, or of multi-session versus single-session cost on ticketed product work.
- All these posts are older than 6 months and predate the Opus 5 and Sonnet 5 generations; the engineering index was not read in full for posts after April 2026.

## What Anthropic's roadmap or changelog indicates is coming

### Takeaway
I found no public roadmap. The changelog and docs show the direction: investment in agent view, messaging, workflows, Projects and cloud, while Teams stay experimental and receive mostly fixes.

### Cited Findings
- A search for "roadmap" or "coming soon" in the full changelog returned nothing [Changelog] — [CHANGELOG](https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md)
- Sequence of launches, in digest or tag order: Routines (Week 16, April 2026), agent view (2026-05-11), `/goal` (Week 20), workflows (Week 22), subagent nesting (Week 24), background subagents by default (Week 27), cross-session messaging (Week 32), fork mode default (Week 33), device cards on phone (Week 34) [Doc] — [What's new](https://code.claude.com/docs/en/whats-new/index)
- The What's new index stops at Week 37 (September 7-11, 2026); later movement is visible only in the changelog [Doc] — [What's new](https://code.claude.com/docs/en/whats-new/index)
- The Teams docs now point to subagents and cross-session messaging first: "Before you set up a team, check whether a lighter option does the job" [Doc] — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Recent versions (2.1.309-2.1.318, up to 2026-11-04) carry many cloud-session and Remote Control lines, resume fixes for workflows, and earlier delivery of `SendMessage` to running background agents (2.1.317) [Changelog] — [CHANGELOG](https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md)
- Preview labels still in force: agent view and scheduled tasks are research preview; Projects and Managed Agents are beta; Teams are experimental [Doc] — [Run agents in parallel](https://code.claude.com/docs/en/agents); [Scheduled tasks](https://code.claude.com/docs/en/routines); [Managed Agents](https://platform.claude.com/docs/en/managed-agents/overview)
- A `/fire` API ships under `experimental-cc-routine-2026-04-01`, with shapes that "may change" [Doc] — [Scheduled tasks](https://code.claude.com/docs/en/routines)

### Inferences
- The native stack is converging from below (processes, worktrees, messaging) and from above (Projects as the coordinator, in the cloud). The boss's remaining layer sits between them: local, durable, graph-aware. Nothing published commits to filling that layer locally, and nothing rules it out.
- The surfaces the boss would adopt are previews with stated instability, so a migration depends on interfaces Anthropic reserves the right to change; agent view's version history already shows frequent behaviour changes.

### Gaps
- No dated Anthropic statement on GA for Teams, agent view or Projects.
- Conference talks, X posts and staff statements were not searched; only one general web search on this returned nothing primary.

## How much of the boss is replaced by what is native today

### Takeaway
Native features replace the boss's plumbing (spawn and lifecycle, worktrees, messaging) and part of its attention signalling. They do not replace the durable dependency graph, the local coordinator's policy, handoffs or the Codex review gate. By my own count across eight components: three replaceable, three partial, two not.

### Cited Findings
Sources for each row are cited in the sections above; the classification column is my judgment.

| Boss component | Native equivalent | Coverage | What stays home-grown |
|---|---|---|---|
| Worker sessions in tmux panes, lifecycle script | `claude --bg --name`, supervisor, `claude agents --json`, `claude respawn` ([Agent view](https://code.claude.com/docs/en/agent-view)) | Replaceable (research preview) | Recovery after reboot |
| Git worktree per worker | `.claude/worktrees/` on dispatch ([Agent view](https://code.claude.com/docs/en/agent-view)) | Replaceable | Project-specific branch rules, since the built-in instruction names only `main`/`master` |
| Messaging | `ListAgents`/`SendMessage`, already adopted ([Cross-session](https://code.claude.com/docs/en/cross-session-messaging)) | Already native | Nothing |
| Stop hook nudging the boss on idle | `notify_when_idle`, one-shot and 12 h expiry; `Notification` hook `agent_completed`; `claude agents --json` ([Cross-session](https://code.claude.com/docs/en/cross-session-messaging); [Agent view](https://code.claude.com/docs/en/agent-view)) | Partial | Re-arming per worker; the hook or a pulse remains simpler |
| Timers escalating blockers to the human | "Needs input" state, `agent_needs_input` hook; Projects' "Waiting on you" ([Agent view](https://code.claude.com/docs/en/agent-view); [Projects](https://code.claude.com/docs/en/claude-projects)) | Partial | Timed re-escalation; subagents cannot use `AskUserQuestion` at all ([Subagents](https://code.claude.com/docs/en/sub-agents)) |
| Fresh session per ticket with handoff files | `claude --bg` per ticket is fresh; `/goal` for a completion check; no native handoff ([Goal](https://code.claude.com/docs/en/goal)) | Partial | Handoff format and content |
| Tracker and objective files with a dependency graph, durable across coordinator death | Teams' blocked tasks are session-scoped; a workflow script is session-bound; Projects document none ([Agent teams](https://code.claude.com/docs/en/agent-teams); [Workflows](https://code.claude.com/docs/en/workflows); [Projects](https://code.claude.com/docs/en/claude-projects)) | Not replaced | All of it |
| Codex as external reviewer of plans and PRs | Workers are always Claude; another tool must come in through MCP. Native `/code-review` and `/ultrareview` are Claude reviewers ([Run agents in parallel](https://code.claude.com/docs/en/agents); [What's new](https://code.claude.com/docs/en/whats-new/index)) | Not replaced | All of it |

### Inferences
- A thinner boss on native primitives would be: coordinator session + on-disk tracker + `claude --bg` per ticket + `claude agents --json` + `SendMessage` + Codex gate. That removes tmux lifecycle and worktree code, at the cost of depending on a research preview. This is a design inference, not something tested.
- Adopting Agent Teams would be a step backwards on the boss's defining property: workers outliving the coordinator. Moving to Projects would trade local hooks, local rules and local machines for a coordinator Anthropic maintains.
- A workflow is a fit inside one ticket or for a fan-out job, not as the day-long outer loop.

### Gaps
- No test was run of 12 `--bg` workers with SendMessage under a real ticket load, so reliability, cost and interaction with the laptop's load rules remain unmeasured.
- The boss repo itself was not read for these notes; its components are as described in the assignment.
