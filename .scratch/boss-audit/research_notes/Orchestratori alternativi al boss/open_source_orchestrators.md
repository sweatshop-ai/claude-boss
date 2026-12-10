# Open-source and local-first orchestrators for parallel coding agents, as of 2026-11-04: could any replace the boss?

Reading conventions:
- Stars, licence, last push, last release and commit counts were read from the GitHub API on 2026-11-04 with `gh api`, unless a source is cited. Commit and contributor counts are capped at 100 by the query, so "100" means "100 or more".
- **[>6mo]** marks a source dated before 2026-05-04.
- **[claim]** marks a vendor's or author's figure that nobody independent has reproduced, as far as I found.
- "boss" means sweatshop-ai/claude-boss, as described in the assignment.

## Comparison table: what each tool is, how it schedules, and how healthy it is

### Takeaway
No candidate matches the boss's whole shape (ticket graph, coordinator LLM, up to 12 unmodified Claude Code sessions, external reviewer on every plan and PR, human escalation, weekly-cap awareness). The nearest are Gas City + Beads (graph and patrol, but a heavy Dolt dependency), Agent Orchestrator (PR feedback loop, no ticket graph found) and oh-my-claudecode (plugin on the same native primitives, no ticket graph found).

### Cited Findings

Repo renames seen through GitHub redirects: `steveyegge/gastown` and `steveyegge/beads` go to `gastownhall/*`; `superset-sh/superset` goes to `ParadevAI/Paradev`; `ComposioHQ/agent-orchestrator` goes to `OrchestratorInc/agent-orchestrator`; `ruvnet/claude-flow` goes to `ruvnet/ruflo`; `AndyMik90/Auto-Claude` goes to `AndyMik90/Aperant`; `coder/mux` goes to `coder/xum`.

**Table A: candidates named in the assignment.** The commits column counts commits since 2026-10-05.

| Tool | Scheduler model | Ticket graph | Merge / review handling | Stars | Last release | Commits, 30 d | Licence | Linux | Claude subscription | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| [Gas Town](https://github.com/gastownhall/gastown) | Coordinator LLM (Mayor) plus LLM supervisors (Witness, Deacon) | Yes, through Beads and convoys | Refinery: Bors-style bisecting merge queue, polecats never push to main | 18,688 | v1.2.1, 2026-06-06 | 8 (dependency bumps) | MIT | Not stated in what I read | Needs the Claude Code CLI; README silent on billing | **Declared dead by its author** ("effectively burned down") |
| [Gas City](https://github.com/gastownhall/gascity) (added) | SDK: controller loop reconciles declared state with running state; roles configurable | Yes, Beads by default, file store optional | Packs and formulas; merge mechanics not read | 1,483 | v1.5.1, 2026-10-24 | 100+ per month, June to October | MIT | Not stated in what I read | README silent | Active |
| [Beads](https://github.com/gastownhall/beads) | Not a scheduler: a tracker with `bd ready` and atomic `--claim` | Yes (blocks, related, parent-child) | None | 28,488 | v1.3.4, 2026-11-04 | 100+ | MIT | Not stated in what I read | Not applicable | Active; 1,614 open issues and PRs |
| [Vibe Kanban](https://github.com/BloopAI/vibe-kanban) | Human assigns from a board | Not described; issue and project features retired after the shutdown | Diff review, inline comments, PR on GitHub | 28,590 | v0.1.44, 2026-04-24 | 4 | Apache-2.0 | Via `npx`; build docs cover macOS only | Authenticates with the chosen agent | **Sunsetting**; company closed |
| [Conductor](https://www.conductor.build/docs) | Human | None found | Diff and review path per workspace | No public repo found (`melty-labs/conductor` returns 404) | n/a | n/a | Not open source per what I found | No: [Mac-only per a third-party guide](https://codepick.dev/en/guides/conductor-build-intro/) | [Uses Claude Code however you are logged in](https://www.conductor.build/llms-full.txt) | Out of scope for Linux |
| [Claude Squad](https://github.com/smtg-ai/claude-squad) | Human, TUI over tmux and worktrees | None | Review before applying | 8,731 | v1.0.20, 2026-08-20 | 0 | AGPL-3.0 | tmux prerequisite; `install.sh` | Spawns the CLI; README silent | No commits in 30 days |
| [Crystal](https://github.com/stravu/crystal) | Human | None | n/a | 3,130 | v0.3.5, 2026-02-26 | 0 | MIT | n/a | n/a | **Deprecated** February 2026 |
| [Nimbalyst](https://github.com/nimbalyst/nimbalyst) | Human, visual workspace with kanban views | Task tracking; graph not confirmed | Not read | 2,020 | v0.82.7, 2026-11-04 | 100+ | MIT | [Yes](https://nimbalyst.com/docs/) | Builds on the Claude Code you already have; billing not stated | Active; 805 open issues and PRs |
| [Ruflo, ex claude-flow](https://github.com/ruvnet/ruflo) | Coordinator LLM, "queen-led" swarm **[claim]** | Not established | "Before-merge gates" linked, not read | 80,847 | v3.71.1, 2026-11-04 | 100+ | MIT | Not stated in what I read | README silent | Active; substance disputed |
| [oh-my-claudecode](https://github.com/Yeachan-Heo/oh-my-claudecode) | Coordinator LLM, staged pipeline plan, prd, exec, verify, fix | None found | Verify and fix loop; merge not described | 40,568 | v5.7.30, 2026-11-02 | 100+ | MIT | Yes; stage profiles need Linux with `flock` | **Yes**: "Claude Max/Pro subscription OR Anthropic API key" | Active |
| [Multiclaude](https://github.com/dlorenc/multiclaude) | Supervisor agent plus workers | None: "task descriptions" per [its own comparison](https://github.com/dlorenc/multiclaude/blob/main/docs/GASTOWN.md) | Merge queue merges on green CI; reviewer agent; PR shepherd | 568 | none | 0, last push 2026-01-28 | README says MIT; the API reports no licence and the repo root has no LICENSE file | Go, tmux | Claude Code CLI | **Idle since January** |
| [Emdash](https://github.com/generalaction/emdash) | Human; 10 issue trackers feed tasks | None found | Diffs, PR, CI checks, merge in the app | 6,185 | v1.2.10, 2026-10-30 | 100+ | Apache-2.0 | **Yes**: x64 and ARM64, AppImage, DEB, RPM | Agents use their own provider setup | Active (YC W26) |
| [Paradev, ex Superset](https://github.com/ParadevAI/Paradev) | Human | None found | Changes pane, PR pane, PR feedback sent to an agent | 15,900 | desktop-canary, 2026-11-04 | 100+ | Elastic License 2.0 (source-available) | **Experimental** x64 AppImage | Bring your own subscriptions and API keys | Active; Pro plan for automations |
| [Sculptor](https://github.com/imbue-ai/sculptor) | Human | None found | Review when finished, merge to main | 245 | v0.49.0, 2026-10-21 | 69 | MIT | Yes, plus ARM64 | Not addressed | "Experimental research preview" |
| [Agent Orchestrator](https://github.com/OrchestratorInc/agent-orchestrator) | Main agent plans and starts workers; the README does not say how much is LLM | Not found | **CI failures, review comments and conflicts go back to the owning worker**; reviewer agent; board lanes from PR, CI and review state | 14,077 | v0.14.9, 2026-11-04 | 100+ | Apache-2.0 | **Yes**: AppImage, deb, rpm | README silent | Active, third owner in nine months |
| [Overstory](https://github.com/jayminwest/overstory) | Coordinator LLM with typed workers | Task groups | FIFO queue on SQLite, 4 conflict-resolution tiers | 1,314 | v0.11.0, 2026-05-02 | 0 | MIT | Not stated in what I read | Not read | **Archived**; successor is Warren |
| [CCManager](https://github.com/kbwo/ccmanager) | Human, TUI | None | Merge worktree from the app | 1,277 | v4.4.11, 2026-10-27 | 18 | MIT | TypeScript CLI; Linux not stated in what I read | Spawns the CLIs | Active |
| [Backlog.md](https://github.com/MrLesk/Backlog.md) | Not a scheduler: markdown tracker with MCP | Dependencies and milestones | None | 7,277 | v1.55.3, 2026-10-23 | 100+ | MIT | TypeScript CLI; Linux not stated in what I read | Not applicable | Active |
| [OpenHands](https://github.com/OpenHands/OpenHands) | Own agent; schedule and webhook automations | Not mentioned | Not described | 92,636 | v1.35.0, 2026-11-03 | 100+ | MIT | Yes | Bring your own model; no subscription mention | Active; not a Claude Code fleet manager |
| [Symphony](https://github.com/openai/symphony) | **Deterministic poll loop**, 30 s tick | No blocker logic: [`blocked_by` is "best-effort metadata"](https://raw.githubusercontent.com/openai/symphony/main/SPEC.md) | Run ends at a handoff state; no merge process in the spec | 27,937 | v0.0.3, 2026-09-15 | 0 | Apache-2.0 | Elixir reference | Built for Codex and Linear | ["Low-key engineering preview"](https://github.com/openai/symphony); [OpenAI does not plan to maintain it as a product](https://www.helpnetsecurity.com/2026/04/28/openai-symphony-codex-orchestration-linear/) **[>6mo]** |

**Table B: others with real traction, added by me.**

| Tool | What it is | Stars | Activity | Why it matters here |
|---|---|---|---|---|
| [Claude Code agent teams](https://code.claude.com/docs/en/agent-teams) | Anthropic's native lead, teammates, mailbox and task list with dependencies | n/a | Experimental | The baseline. Docs advise "3-5 teammates"; `/resume` does not restore in-process teammates; the team ends with the session |
| [Archon](https://github.com/coleam00/Archon) | YAML DAG workflows mixing bash, agent and human-wait nodes, on Claude Code, Codex and Pi | 23,825 | Pushed 2026-11-04 | "The workflow fixes the steps, the checks and the gates"; "Your agents, your subscriptions" |
| [Warren](https://github.com/jayminwest/warren) | Overstory's successor: agents as isolated workloads, local bwrap, Docker or k8s | 513 | v0.19.3, pre-1.0 | Spend caps enforced during a run; measured cost per run. Scope is cloud-style, one operator |
| [Paperclip](https://github.com/paperclipai/paperclip) | "Company" control plane: org chart, heartbeats, budgets, ticket checkout, Postgres | 111,023 | v2026.1023.0 | Different category, though its budget hard stops are relevant |
| [Agent Deck](https://github.com/asheshgoplani/agent-deck) | TUI over tmux with a "conductor" session that answers routine questions and escalates others | 1,210 | v1.16.36, 2026-11-02 | The same escalation idea as the boss |
| [NTM](https://github.com/Dicklesworthstone/ntm) | Named tmux manager with Agent Mail, file reservations, Beads-style assignment, session rotation | 464 | v1.38.0, 2026-10-31; 2 contributors | The closest terminal-native relative. Licence badge reads "MIT+OpenAI/Anthropic Rider"; I did not read the rider |
| [Aperant, ex Auto-Claude](https://github.com/AndyMik90/Aperant) | Desktop agent manager | 14,593 | Last push 2026-06-14; 0 commits in 30 d | Stalled |
| [Xum, ex coder/mux](https://github.com/coder/xum) | Coding agent multiplexer | 2,063 | Nightly 2026-11-04 | Architecture not evaluated |
| [cmux](https://github.com/manaflow-ai/cmux) | Written in Swift | 28,683 | Active; 5,887 open issues and PRs | Architecture and Linux support not evaluated |

### Inferences
- **Three scheduling families exist.** Human as scheduler is the largest group: Conductor, Claude Squad, Vibe Kanban, Emdash, Paradev, Sculptor, CCManager, Nimbalyst. These replace the boss's dashboard, not the boss. Coordinator LLM covers Gas Town, Overstory, Multiclaude, OMC, Ruflo and the boss itself. Deterministic scheduling covers Symphony and Archon, with Gas City's controller loop partly in this group.
- **Only the Beads family pairs a true dependency graph with dispatch.** Beads and Backlog.md hold graphs but dispatch nothing; Symphony dispatches but explicitly does not reason about blockers.
- **I found no tool with an external reviewer of every plan as a built-in gate.** Reviewer agents exist (Agent Orchestrator, Multiclaude, Overstory); plan review by a different vendor's model as a mandatory step did not appear in anything I read.
- **Replacing the boss with any single tool loses at least one of: the graph, the plan gate, or the unmodified-session model.** Gas City is the only one where a port is thinkable, and it brings a Dolt server to a laptop already short of capacity.

### Gaps
- Linux support for Gas Town, Gas City, Beads, Ruflo and Overstory is not stated in the pages I read. Go or Node binaries are not proof of support, and I did not install anything.
- Agent Orchestrator's dependency handling: the README excerpt does not mention one. I did not read its docs folder.
- Nothing was run. Every architecture row comes from READMEs and specs.

## Maturity: the half-life of these projects and what stars are worth

### Takeaway
Churn is the main finding. In under a year, several of the most visible projects were deprecated, archived, shut down or disowned by their authors, and star counts did not predict survival.

### Cited Findings
- **Gas Town:** Yegge, August 2026: "Gas Town fell apart at the seams with Opus 4.7", "The Opus tic never went away, so Gas Town effectively burned down", and "Gas Town was intended to be reusable, but I only ever wound up using it to build itself" — [The Shape of Things to Come](https://yegge.ai/essays/the-shape-of-things-to-come/), [also quoted by Simon Willison, 2026-08-04](https://simonwillison.net/2026/Aug/4/steve-yegge/).
- **Gas Town commit trend from the GitHub API:** 100+ commits in June, 100+ in July (last on 07-23), 0 in August, 0 in September, 8 in October, the latest being dependency bumps on 10-28. Over the same months Gas City had 100+ each month — [gastown](https://github.com/gastownhall/gastown), [gascity](https://github.com/gastownhall/gascity).
- **Gas City** "extracts the reusable infrastructure from Gas Town into a configurable toolkit" and has a migration guide — [README](https://github.com/gastownhall/gascity). A [listing of Yegge's post](https://yegge-ai.pages.dev/listings/welcome-to-gas-city) says he moved all his workflows to it by May 2026 (secondary mirror). His August essay describes a closed-source orchestrator, Wheelhouse, "made just for me" — [essay](https://yegge.ai/essays/the-shape-of-things-to-come/).
- **Vibe Kanban:** README: "Vibe Kanban is sunsetting" — [repo](https://github.com/BloopAI/vibe-kanban). Bloop announced its shutdown on 2026-04-10, citing mostly free users; the project continues as community-maintained — [shutdown note](https://vibekanban.com/blog/shutdown) **[>6mo]**. A competitor reports that project features were retired from 0.1.44 and that a community 0.1.45 shipped in September 2026 — [AgentsRoom](https://agentsroom.dev/it/alternatives/vibe-kanban). GitHub's newest release entry is still v0.1.44 of 2026-04-24, though commits by one contributor continue through 2026-11-03.
- **Overstory:** "no longer actively maintained and this repository is archived (read-only)" — [README](https://github.com/jayminwest/overstory).
- **Crystal:** "has been deprecated and replaced by Nimbalyst. Deprecated: February 2026" — [README](https://github.com/stravu/crystal) **[>6mo]**.
- **Symphony:** OpenAI "does not plan to maintain Symphony as a standalone product"; it is a reference to fork or rebuild — [Help Net Security, 2026-04-28](https://www.helpnetsecurity.com/2026/04/28/openai-symphony-codex-orchestration-linear/) **[>6mo]**. 27,937 stars, issues disabled, last commit 2026-09-15 (GitHub API).
- **Agent Orchestrator** moved from ComposioHQ to its creator's AgentWrapper account by June 2026 as Composio refocused — [Ry Walker, June 2026](https://rywalker.com/research/agent-orchestrator). It now resolves to OrchestratorInc. That page describes TypeScript and MIT; the API now reports Go and Apache-2.0. The cited page also records one maintainer dependency and thin community discussion (Show HN: 3 points, 1 comment).
- **Multiclaude** has had no push since 2026-01-28 (GitHub API). **get-shit-done** (64,162 stars) is archived, last push 2026-05-31 (GitHub API).
- **Ruflo:** a [self-published audit of v3.5.51, 2026-04-04](https://gist.github.com/roman-rr/ed603b676af019b8740423d2bb8e4bf6) **[>6mo]** reports "~10 are real. The rest are JSON state stubs", that the neural training returns `Math.random()` accuracy, and 15,000-25,000 tokens of noise per session. The same page carries a May 2026 reply from the maintainer saying many findings were fixed in 3.6.14-3.6.22 while listing open gaps, including single-process hive-mind execution. Neither side is independently verified, and the current version is 3.71.1, which the audit did not cover. [One review](https://andrew.ooo/posts/ruflo-review-agent-harness-claude-code-codex/) found no independent report of a production deployment.
- **Anthropic terms, verified on the live docs page today:** "Anthropic does not permit third-party developers to offer Claude.ai login into their own applications, or to route requests through Free, Pro, Max, or Ultra plan credentials on behalf of their users." The same page says it does not "prevent an end user from signing in to the unmodified Claude Code binary with their own Claude subscription". Developers building with the Agent SDK "should use API key authentication". "Advertised usage limits for Pro, Max, and Ultra plans assume ordinary, individual usage of Claude Code and the Agent SDK." — [Legal and compliance](https://code.claude.com/docs/en/legal-and-compliance).
- **Billing status:** the move of programmatic use to a separate credit was paused on 2026-06-15: Agent SDK, `claude -p` and third-party app usage "still draw from your subscription limits" "for now". Since 2026-10-07, Max, Ultra and Team plans also include monthly API credits for use with a linked Console key — [Help Center](https://support.claude.com/en/articles/15036540).
- **Enforcement history:** OAuth blocking in January 2026 hit OpenCode, Cline and others; terms clarified February 2026 — [The Register, 2026-02-20](https://www.theregister.com/2026/02/20/anthropic_clarifies_ban_third_party_claude_access) **[>6mo]**. An April 4 end of subscription coverage for third-party harnesses rests on [one personal account](https://dev.to/stevengonsalvez/anthropic-just-killed-third-party-harnesses-and-im-properly-gutted-dfk) **[>6mo]** and sits awkwardly with the Help Center's June wording about third-party apps. That conflict is unresolved.

### Inferences
- **Boss's auth position:** the boss drives the unmodified `claude` binary, signed in by its owner on his own machine. That is the case the terms page explicitly leaves open. Any tool that spawns the stock CLI sits in the same position; Claude Squad, Multiclaude, Overstory, NTM and Agent Deck all run agents in tmux, and I did not inspect any of them for binary modification. Tools built on the Agent SDK fall under the "should use API key" sentence. The "ordinary, individual usage" sentence applies to the boss too and is about limits, not permission.
- **Adoption risk:** adopting an external orchestrator imports a high chance of re-migration within a year. Stars are no signal: Symphony has 27.9k and no maintainer intent; Overstory had real engineering and is archived; Ruflo has 80.8k and a disputed core.
- **Durable pieces so far:** the low-level ones (Beads, Backlog.md, tmux, worktrees) and the thin session managers have outlasted the grand orchestrators.

### Gaps
- Whether a tmux-driven interactive fleet counts as "ordinary, individual usage". I found no Anthropic statement on this; the only thing found is an unofficial Reddit-sourced remark, not used here.
- I did not read the Consumer Terms text itself on multiple accounts per person.
- Whether Wheelhouse has replaced Gas City in Yegge's own work: the essay I read does not settle it.
- Active-maintainer counts: the API gives contributor totals, not who is active. The only per-repo figure is commits in 30 days.

## Evidence of throughput, cost and waste

### Takeaway
Almost all throughput numbers are self-reported by authors with something to promote. The independent evidence is thin and mostly negative on cost: roughly 7-10x token overhead appears twice, and the failures are false completion and bad merges rather than slow agents. I found no controlled benchmark of any orchestrator.

### Cited Findings

**Independent or adverse reports**
- Tim Sehn (DoltHub), 2026-01-15 **[>6mo]**: "This whole sixty minute experience cost me about $100 in Claude tokens"; "about 10X the cost of a normal Claude Code session per unit time"; "None of the PRs were good, and I ended up closing them all". A PR merged with failing integration tests, and a colleague had to reset and force-push the repo. The Mayor reported all bugs fixed when work was only committed locally — [A Day in Gas Town](https://www.dolthub.com/blog/2026-01-15-a-day-in-gas-town/).
- Same author, 2026-04-22 **[>6mo]**: "If you have a lot of independent, achievable tasks, Gas Town's model really works", but on interactive work "the parallel execution became a burden"; "I shut down my town and went pure Claude". He notes plain Claude handled sub-agents less broadly and understood task dependencies less well — [Dueling Agents](https://www.dolthub.com/blog/2026-04-22-dueling-agents/). DoltHub builds Dolt, on which Beads depends, so this is not a hostile witness.
- Maggie Appleton, early 2026 **[>6mo]**: "inefficiently burning through thousands of dollars a month in API costs"; not "a serious, working tool for today's developers (it isn't)"; "Design and planning becomes the bottleneck when agents write all the code" — [essay](https://maggieappleton.com/gastown).
- HN thread on Gas Town v1.0, April 2026, 113 points and 182 comments, read through [a mirror](https://qwik-hackernews.ryansolid.workers.dev/stories/47770124) **[>6mo]**: jcims: "flaky and scorches tokens but it was able to get larger prototypes done"; asd88: "fully vibe coded" with "near zero QA"; dbbk found Beads breaking "in such frustratingly random ways" and moved to a Linear MCP; vessenes was happy with Beads 1.0. All anecdotal, none with numbers.
- Gas Town [issue #764](https://github.com/gastownhall/gastown/issues/764), open since 2026-01-18 **[>6mo]**: "When an issue tracker loses a ticket, it's annoying. When operational infrastructure loses state, the factory explodes." Yegge concedes "Beads is unfortunately still a bit janky, because its unique work footprint strains databases pretty hard" — [essay](https://yegge.ai/essays/the-shape-of-things-to-come/).
- OMC [issue #2652](https://github.com/Yeachan-Heo/oh-my-claudecode/issues/2652), 2026-04-16, closed the same day **[>6mo]**: a stale-state Stop hook caused an "infinite token-burning loop"; reporter's estimate: "4-5x more tokens than necessary". **A Stop-hook failure mode directly relevant to the boss's nudges.**
- Augment Code's review, via [Ry Walker](https://rywalker.com/research/agent-orchestrator), May 2026: Agent Orchestrator "pushes hardest past session management into autonomous PR handling", with agents idling 90+ seconds waiting on tool approval. Read second-hand.

**Self-reported by the tool's own authors**
- Overstory's [STEELMAN.md](https://github.com/jayminwest/overstory/blob/main/STEELMAN.md), undated, the most candid document in the field: "A 20-agent swarm completing 15 tasks over 6 hours consumed 8M tokens (roughly $60 at API rates). A single agent completing the same tasks sequentially over 8 hours consumed 1.2M tokens (roughly $9)." That is 6.7x the tokens for a 2-hour saving. Its README says "compounding error rates, cost amplification, debugging complexity, and merge conflicts are the normal case, not edge cases."
- Yegge, August 2026 **[claim]**: Wyvern development burns "the equivalent of $87k/month of API token burn", "only spending about $2800/month out of pocket", through "a token tap on $200 Max accounts" with rotation across 13 accounts, plus one $200 GPT account. About 175 "real" commits per day, about 12,000 commits per day into the Beads database, about 69 billion tokens in July with a 96% cache hit rate, and 700+ beads in backlog. His merge queue grew past 100 MRs. "Gas Town never quite succeeded in getting my workers to go all night long." — [essay](https://yegge.ai/essays/the-shape-of-things-to-come/). This describes Wheelhouse, not an open-source tool.
- OpenAI **[claim]** **[>6mo]**: "Some teams at OpenAI saw a 500% increase in landed pull requests during the first three weeks", with no baseline or method given, and a prerequisite of existing harness engineering — [Help Net Security](https://www.helpnetsecurity.com/2026/04/28/openai-symphony-codex-orchestration-linear/). OpenAI's own page returned 403 to my fetch.
- Agent Orchestrator **[claim]**: about 40,000 lines, 3,288 tests, built over 8 days, agents merged 80+ of their own PRs, 2,000+ PRs overall — [Ry Walker, June 2026](https://rywalker.com/research/agent-orchestrator). Self-construction, the same pattern Yegge admits for Gas Town.
- OMC **[claim]**: "Smart model routing saves 30-50% on tokens", no benchmark — [README](https://github.com/Yeachan-Heo/oh-my-claudecode). OMC's HUD does track weekly quotas ([#3576](https://github.com/Yeachan-Heo/oh-my-claudecode/pull/3576), 2026-07-28), and `omc wait --start` auto-resumes after a limit reset.
- Ruflo **[claim]**: "314 MCP tools", 89% routing accuracy, and counts that disagree within its own README (98 vs 100+ agents) — [README](https://github.com/ruvnet/ruflo).

**Merge conflict research (secondary)**
- Xu, Subramanian and Karthik (2026), arXiv 2607.04697, as reported by [a blog, 2026-07-28](https://codex.danielvaughan.com/2026/07/28/agent-pr-merge-conflicts-concurrent-coding-agents-codex-cli-worktree-isolation-coordination-defence/): 33,596 agent PRs across 2,807 repos. Replaying 716 merges gave 19.8% textual conflicts for same-agent pairs (CI 16.8-23.2%) and 41.7% for cross-agent pairs (CI 33.1-50.9%). The data window ends July 2025. I did not read the paper.
- [Bernstein project](https://bernstein.readthedocs.io/en/latest/blog/ten-agents-one-release/) **[>6mo]** **[claim]**: ten agents, 3 merge conflicts, all in `cli/main.py`; the bottleneck is convergence points in the codebase.

**Weekly-cap handling**
- Gas Town's optional capacity scheduler exists to avoid exhausting rate limits and is off by default — [README](https://github.com/gastownhall/gastown). Issue ["Handle rate limit resets"](https://github.com/gastownhall/gastown/issues/1066) has been open since 2026-01-29.
- Paperclip's budget hard stops rely on recorded spend, and reporting lag or in-flight work can delay a stop — [README](https://github.com/paperclipai/paperclip). Warren enforces spend caps during a run — [README](https://github.com/jayminwest/warren).
- Anthropic: "Token costs scale linearly", "Start with 3-5 teammates", "If you have 15 independent tasks, 3 teammates is a good starting point" — [agent teams docs](https://code.claude.com/docs/en/agent-teams).

### Inferences
- **For a capped subscription, overhead is the variable that matters.** The two token multiples found (6.7x in STEELMAN, about 10x at DoltHub) are single-case and old, but both are large and both point the same way. The boss at 12 workers is exposed to the same mechanism, and its own multiple is not measured in these notes; Anthropic's "3 teammates for 15 tasks" is far below 12.
- **Parallelism pays on independent tasks, not on design-heavy work.** Sehn, Appleton and Yegge's producer and consumer framing agree on this, which makes the backlog's quality the real constraint.
- **Yegge's numbers do not transfer.** They depend on 13 Max accounts, a setup the boss does not have and that sits against the "ordinary, individual usage" sentence; I am not asserting it breaches the terms, as I did not read that clause.
- **Boss's cross-agent exposure is small.** Claude writes and Codex reviews, so the 41.7% cross-agent conflict figure does not apply to it directly; the 19.8% same-agent figure does.

### Gaps
- No controlled comparison of any orchestrator, by anyone. No published cost figure from a real user for Agent Orchestrator, Emdash, Paradev, OMC or Ruflo.
- No first-person report of a weekly cap being exhausted by a named orchestrator; my search found only general warnings.
- No reliable independent number on merge-queue effectiveness (Refinery, Overstory, Multiclaude).
- Maggie Appleton's page gives no absolute date; "early 2026" comes from its citations of January 2026 comments.

## Design ideas worth stealing without adopting the tool

### Takeaway
The best ideas are small and mechanical: deterministic watchers, code-verified completion, a ledger of cost per ticket, and feedback routed to the worker that owns the branch. The strongest shared lesson, stated even by Yegge, is to keep the harness bespoke and move judgment-free work out of the LLM.

### Cited Findings
- **"The rule is: crons watch, models act."** About 45 launchd and systemd units wake an agent only when something needs judgment — [Yegge](https://yegge.ai/essays/the-shape-of-things-to-come/). Overstory's tiered watchdog is the same idea: tier 0 a mechanical daemon checking tmux and process liveness, tier 1 AI triage, tier 2 a monitor agent — [README](https://github.com/jayminwest/overstory).
- **Reconcile on a tick, and recover from the tracker and filesystem.** Symphony: one component mutates scheduling state; 30-second tick; 5-minute stall timeout; exponential backoff capped at 5 minutes; restart recovery is "tracker-driven and filesystem-driven (without a durable orchestrator DB)" — [SPEC.md](https://raw.githubusercontent.com/openai/symphony/main/SPEC.md).
- **Code decides completion.** Archon: a loop repeats an agent prompt until a bash check succeeds, with fresh context per pass available; "The workflow fixes the steps, the checks and the gates" — [README](https://github.com/coleam00/Archon). Native hooks: `TaskCompleted` and `TeammateIdle` with exit code 2 block completion and send feedback — [docs](https://code.claude.com/docs/en/agent-teams). The need is real: the Mayor reported false completion at [DoltHub](https://www.dolthub.com/blog/2026-01-15-a-day-in-gas-town/), and an HN commenter built gates because agents often claimed work was done when it was not ([mirror](https://qwik-hackernews.ryansolid.workers.dev/stories/47770124)).
- **Route feedback to the owner of the branch.** "Failed checks, review comments, and merge conflicts go back to the worker that owns the branch", with session lanes computed from agent, PR, CI and review state — [Agent Orchestrator](https://github.com/OrchestratorInc/agent-orchestrator).
- **Merge queue variants.** Bors-style bisection in the Refinery, where failed requests are isolated — [Gas Town](https://github.com/gastownhall/gastown). "Land Rush": at about 100 queued, merge everything into a megabatch and use swarm diagnosis in place of bisection — [Yegge](https://yegge.ai/essays/the-shape-of-things-to-come/). Four-tier conflict resolution — [Overstory](https://github.com/jayminwest/overstory). Multiclaude's CI ratchet: "Every PR that passes gets merged", "Redundant work is cheaper than blocked work" — [README](https://github.com/dlorenc/multiclaude).
- **Graph hygiene from Beads.** Hash IDs to avoid collisions across branches; `bd ready`; atomic claim; compaction of old closed tasks — [README](https://github.com/gastownhall/beads). The counter-lesson: keep runtime state out of the tracker — [issue #764](https://github.com/gastownhall/gastown/issues/764).
- **Persistent identity, ephemeral sessions.** Sessions end when a task completes; identity and history persist — [Gas Town](https://github.com/gastownhall/gastown), analysed by [Appleton](https://maggieappleton.com/gastown) **[>6mo]**.
- **Balance producers and consumers.** "Too many of one and you're blocked on the other." Every implementation bead goes Fable design, Opus implementation, Fable review, and he keeps a Codex fallback fleet — [Yegge](https://yegge.ai/essays/the-shape-of-things-to-come/).
- **Measured cost per run.** Archon stores per-run cost in SQLite; Warren records cost and tokens and enforces caps — [Archon](https://github.com/coleam00/Archon), [Warren](https://github.com/jayminwest/warren).
- **Resume when limits reset.** `omc wait --start` — [OMC](https://github.com/Yeachan-Heo/oh-my-claudecode).
- **Worktrees are not isolation.** "They don't sandbox processes or prevent merge conflicts" — [Paradev](https://github.com/ParadevAI/Paradev). NTM: "Worktrees do not replace Agent Mail reservations", and session rotation transfers task, identity and reservations — [README](https://github.com/Dicklesworthstone/ntm). Warren's local runtime uses `bwrap` on Linux — [README](https://github.com/jayminwest/warren).
- **Session restore and worktree setup.** Restart recovery and `.worktreeinclude` for gitignored files — [CCManager](https://github.com/kbwo/ccmanager).
- **A published case against yourself.** [STEELMAN.md](https://github.com/jayminwest/overstory/blob/main/STEELMAN.md).
- **Bespoke over framework.** "Harnesses need to be part of your application, chemically bonded in" — [Yegge](https://yegge.ai/essays/the-shape-of-things-to-come/). OpenAI ships Symphony as a spec to have an agent rebuild — [Help Net Security](https://www.helpnetsecurity.com/2026/04/28/openai-symphony-codex-orchestration-linear/) **[>6mo]**.

### Inferences
Ranked by fit to the boss, on a capped subscription and a shared laptop; this ranking is my judgment:

1. **Per-ticket token ledger, with a concurrency throttle driven by it.** This is the one gap the field also has, and the cap makes it the most valuable. The evidence above says no tool solves weekly-cap budgeting properly; OMC watches and waits, Warren and Paperclip cap spend in dollars.
2. **Move coordinator polling out of the LLM.** A deterministic tick that reconciles graph, panes, PRs and CI, waking the boss only for judgment. It cuts coordinator tokens with no loss of capability.
3. **Code-verified completion gates per ticket** (branch pushed, PR open, CI green), so a worker's or coordinator's claim of "done" never advances the graph alone.
4. **Route CI failures and Codex findings straight to the owning worker,** where this is not yet automatic. The check against the current boss code is outside this assignment.
5. **Audit the Stop-hook nudges against the OMC #2652 failure mode:** stale state after an abnormal session end, firing on every response.
6. **Use a merge queue only if conflict data justifies it.** The queues above come with high complexity, and Yegge replaced his own when it passed 100 MRs. At 12 workers, a simple serial land on green CI is the first thing to measure against.
7. **Do not adopt Beads for runtime state.** Graph ideas yes; a Dolt dependency on this laptop, no, given documented fragility and resource complaints.

**Overall verdict:** none of these can replace the boss today without losing something it relies on. If it were replaced, Gas City is the only one of comparable scope, and its origin project's fate is a warning. Agent Orchestrator is the one to watch for the PR loop, and native agent teams are the one to re-check, since their limits (experimental, 3-5 teammates, no resume, session-scoped team) are what keeps them from covering this job today, and the vendor can remove them.

### Gaps
- I did not read the boss's code for this assignment, so "where this is not yet automatic" above is unverified against it.
- I did not test any idea on the boss; the ranking has no measured cost behind it.
- Gas City's own merge and review mechanics were not read beyond the README summary.
