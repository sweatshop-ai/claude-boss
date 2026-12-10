# Commercial and cloud coding-agent platforms as a replacement for a local orchestrator (November 2026)

Conventions. All pages were read on 2026-11-04. A vendor page with no date of its own is dated "read 2026-11-04, undated". Tags: **[CLAIM]** = vendor statement, not independently checked. **[2ND]** = secondary source, primary not opened. **[>6mo]** = the data or source is older than 2026-05-04. Vendor docs are authoritative for what a product offers and are tagged only when they state performance or capability in marketing terms. Pages were read through a fetch tool that summarizes them, except the Anthropic docs, which came back as full text.

## How does each platform handle ticket dependency graphs, parallelism, review gates, merges and escalation to a human?

### Takeaway
None of the ten documents a scheduler that takes a ticket dependency graph and releases work as blockers merge. Parallelism and PR creation are standard. Claude Code Projects and Factory Missions come closest, and in both the sequencing is decided by an LLM orchestrator, with no documented graph that enforces it.

### Cited Findings

**Claude Code on the web and Projects (Anthropic)**
- Projects: one conversation where Claude starts a thread per task. Public beta on Pro, Max and Ultra, rolling out gradually with a waitlist, and "aren't offered on Team or Enterprise plans yet" — [Projects docs](https://code.claude.com/docs/en/claude-projects.md)
- Concurrency: "There's no fixed number", and a limit you ask for is "a preference rather than a cap". The enforced limit is 500 new threads per day across projects — [Projects docs, Usage and cost](https://code.claude.com/docs/en/claude-projects.md)
- Dependencies: a thread limit is an instruction Claude keeps to, not an enforced setting. By default a thread branches from the repository's default branch. A search of the page for dependency, ordering and sequencing language found no ticket-dependency feature — [Projects docs](https://code.claude.com/docs/en/claude-projects.md)
- Review and merge: a thread watches its PR with auto-fix on, pushes fixes for CI failures and review comments, and replies when checks pass. Cards offer Resolve conflicts, Fix CI, Address comments and Merge it. "Merge it" sends that instruction to the thread as a message from you — [Projects docs](https://code.claude.com/docs/en/claude-projects.md)
- Merge conflicts: "GitHub does not emit a webhook when the base branch advances and creates a merge conflict, so auto-fix can't react to conflicts on its own" — [Cloud sessions docs](https://code.claude.com/docs/en/claude-code-on-the-web)
- Escalation: Overview pane states include Ready for review, Waiting on you, Landing and Idle. A permission prompt lives inside the thread, and telling the project conversation to go ahead does not reach it. Desktop notifications exist; in a browser there is only a dot on the Overview button — [Projects docs](https://code.claude.com/docs/en/claude-projects.md)
- Configuration loss in cloud threads: they do not read permission rules from `.claude/settings.json`, and skills committed to a repo's `.claude/skills/` do not load — [Projects docs](https://code.claude.com/docs/en/claude-projects.md)
- Idle expiry: a session waiting on an MCP approval counts as inactive and can expire during that wait. After a reclaimed VM, background shell commands, subagents and session-scoped schedules are not restored — [Cloud sessions docs](https://code.claude.com/docs/en/claude-code-on-the-web)

**OpenAI Codex cloud**
- Each task gets its own workspace and keeps running while the computer sleeps. You review files and test results, then commit or open a PR. No concurrency limit, dependency or merge feature is described — [Codex Cloud docs](https://learn.chatgpt.com/docs/cloud)
- Cloud features include cloud chats, GitHub PR reviews, Slack and Linear on Plus and above — [Codex pricing](https://learn.chatgpt.com/docs/pricing)

**Cursor cloud agents**
- Isolated VMs; "as many agents as you want in parallel", no cap stated **[CLAIM]**; agents produce "merge-ready PRs" with screenshots and logs **[CLAIM]**; multi-repo work opens one PR per repo. Merging is not described — [Cursor cloud agent docs](https://cursor.com/docs/cloud-agent)

**Devin (Cognition)**
- The docs advise "Split big projects into sub-tasks across sessions and run them in parallel" and mention "child sessions spawned by another Devin session". Devin Review auto-review rules are configured under Settings > Review. Linear integration comes with Pro. Only the first 100k of 3.4M characters was read — [Devin docs, llms-full](https://docs.devin.ai/llms-full.txt)

**Google Jules: being shut down**
- Changelog, Oct 29 2026: sessions can be finished until Nov 11 2026, then Jules becomes read-only, and it winds down on Dec 31 2026. Google points to Antigravity. The turndown page carries an export prompt that reads stored CLI credentials; anyone exporting should read it before running it — [Jules changelog](https://jules.google/docs/changelog/)

**GitHub Copilot cloud agent**
- Starts from github.com/copilot, the Agents tab, issues, Slack, Teams and more. Automations run on a schedule or on repo events. "One pull request per task", one branch at a time. Actions-based sessions are limited to one repo and 59 minutes, which "cannot be extended"; cloud sandboxes can work across repos — [About Copilot cloud agent](https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent)
- Cloud sandboxes reached GA on paid plans from Oct 28 2026, with no one-hour limit and snapshot resume **[CLAIM]**. Local machines can be registered as environments through GitHub Mission Control — [GitHub changelog, 2026-10-28](https://github.blog/changelog/2026-10-28-work-from-anywhere-with-a-new-connected-copilot-cloud-experience/)
- Hardest review gate of the group. If approvals are required, "your approval of a Copilot pull request won't count" and "another reviewer must approve". Workflows do not run on Copilot's pushes until someone clicks Approve and run workflows; this can be configured off. Agent Merge ("Watch and fix") fixes failed workflows and conflicts — [Review output from Copilot](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/cloud-agent/review-copilot-prs)
- The agent cannot mark its PR ready, or approve or merge it — [Copilot risks and mitigations, via search summary](https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/risks-and-mitigations)

**Factory (Droid Missions)**
- Multi-day work is split into milestones and features with an orchestrator, workers and validators. Mission Control is used to monitor, unblock workers and redirect the orchestrator. Headless mode: `droid exec --mission` **[2ND for the milestone description]** — [Factory Missions reference](https://docs.factory.com/features/missions/reference.md); [Missions CLI docs](https://docs.factory.ai/cli/features/missions/running-cli.md)
- Validation milestones can be turned off with `skipScrutiny` and `skipUserTesting`. `keepSystemAwakeDuringMissions` defaults to true. The reference page does not cover dependencies, git/PR handling or escalation — [Factory Missions reference](https://docs.factory.com/features/missions/reference.md)
- A community issue reports mission-artifact corruption causing replay churn because scheduling trusts a mutable `features.json`. One user report, read through a proxy URL, not confirmed — [Factory issue 974](https://github.gg22.workers.dev/Factory-AI/factory/issues/974)

**Warp (Oz, Factories)**
- Linear is a supported trigger. `--parent-run-id` starts a run as a child of another. `--max-concurrent-tasks` is set per Docker worker, and multiple workers can share one worker ID. Claude Code and Codex are available as harnesses — [Warp self-hosting overview](https://docs.warp.dev/agent-platform/cloud-agents/self-hosting/); [Docker backend](https://docs.warp.dev/agent-platform/cloud-agents/self-hosting/managed-docker); [Oz CLI reference](https://docs.warp.dev/reference/cli/); [Warp blog](https://www.warp.dev/blog/multi-harness-cloud-agent-orchestration)

**Linear**
- A ticket layer, not an execution platform. You delegate an issue to an agent or @mention it; third-party agents are installed by admins — [Agents in Linear](https://linear.app/docs/agents-in-linear)
- Linear's own coding sessions use Claude Code or Codex in a cloud environment and return a draft PR to the Reviews tab. Existing GitHub permissions and review requirements decide what ships. One repository per environment — [Coding sessions](https://linear.app/docs/coding-sessions)
- That page and the agents page say nothing on agents honouring blocking relations — [Agents in Linear](https://linear.app/docs/agents-in-linear); [Coding sessions](https://linear.app/docs/coding-sessions)

**Amp (Orbs)**
- One machine per thread, keeps running after you disconnect. A burst of 20 metered orbs per user, then one new orb every five minutes; later starts wait with an estimated time shown, and higher limits go through support. Agent to Agent and Automations & Webhooks are listed; their pages were not read — [Amp Orbs](https://ampcode.com/manual/orbs)

### Inferences
- The dependency graph, the merge queue that keeps concurrent work from conflicting, and the single escalation channel remain things you build yourself, on all ten. Linear can hold the graph. Nothing documented here reads it and releases work.
- Merge order is the sharpest gap. Anthropic's docs state that base-branch conflicts do not trigger auto-fix. With 12 parallel agents on shared repos, that is the case that happens most, given the 19.8% same-agent conflict rate under the third key question.
- Copilot's rule that the requester's approval does not count needs a second reviewer wherever approvals are required. The other two partners are non-technical, so on such repos it becomes a bottleneck rather than a safeguard.

### Gaps
- Factory: how Missions order features and whether workers run in parallel. The reference page does not say, and the other Missions pages were not read in full.
- Devin: the remaining 97% of `llms-full.txt` was unread, including any parent/child orchestration detail.
- Copilot: no doc I read uses the name "Agent HQ". Third-party agent coverage came from billing docs and secondary pricing articles only.
- Amp: Agent to Agent and Automations pages unread.
- Whether any vendor has a dependency feature not exposed in these pages. Absence here means "not documented on the pages read", not proof of non-existence.

## What does each cost for about 12 parallel agents under heavy use, and what are the limits?

### Takeaway
No vendor publishes a price for 12 agents, because the driver is tokens, not seats. The decisive fact is that Claude cloud sessions consume the same plan limits as local ones, so moving to Anthropic's cloud does not relieve the weekly cap. A real second capacity pool means a different vendor or metered spend.

### Cited Findings

| Platform | List prices (read 2026-11-04) | Limits relevant to 12 parallel agents | Source |
|---|---|---|---|
| Claude Code cloud | Included in Pro, Max, Ultra, Team; no separate VM charge | "Share rate limits with all other Claude and Claude Code usage"; parallel tasks consume proportionately more. A project reaching the limit waits and resumes at reset; overage only with usage credits on | [Cloud docs](https://code.claude.com/docs/en/claude-code-on-the-web), [Projects](https://code.claude.com/docs/en/claude-projects.md) |
| Codex | Plus $20; Pro from $100 ($100/$200/$500); Business $20/user annual, $25 monthly (2+ users) | Local and cloud share one pool, cloud tasks "may use more". Pro has no five-hour limit at present; weekly limits "may also apply". GPT-6.1 Sol 15–160 local messages per 5 h on Plus/Business (estimate). No parallel limit stated | [Codex pricing](https://learn.chatgpt.com/docs/pricing) |
| Cursor | Plus $8 intro; Premium $30; Super $100; Ultra $200; Teams $30+/user. Undated | Cloud agents from Premium up. Weekly pool shared with Grok. **Third-party models billed at API list price, outside the pool**. No numeric agent limits | [Cursor pricing](https://cursor.com/pricing) |
| Devin | Pro $20; Max $200; Teams $80 team fee + $40/full dev seat, up to 200 users. Undated | Pricing table shows "Up to 10" and "Unlimited" concurrent sessions; extraction did not map them to plans. A search summary of the official docs puts Teams at unlimited. Extra usage at "API pricing" | [Devin pricing](https://devin.ai/pricing), [Devin docs](https://docs.devin.ai/llms-full.txt) |
| Jules | Being shut down | 15 / 100 / 300 tasks per day; 3 / 15 / 60 concurrent, until turndown | [Jules limits](https://jules.google/docs/usage-limits/), [changelog](https://jules.google/docs/changelog/) |
| Copilot | Pro $10 (1,500 credits); Pro+ $39 (7,000); Max $100 (20,000). 1 credit = $0.01 | Cloud and third-party agents consume credits by token. Credits reset monthly, no rollover. Sandbox compute draws on the Actions entitlement from Nov 2026 | [Copilot billing](https://docs.github.com/en/copilot/concepts/billing/usage-based-billing-for-individuals), [changelog](https://github.blog/changelog/2026-10-28-work-from-anywhere-with-a-new-connected-copilot-cloud-experience/) |
| Factory | Pro $20; Plus $100 (~5x); Max $200 (~10x); Teams $60/team + $40/seat, up to 10 seats. Undated | Only relative multiples published; no token figures | [Factory pricing](https://factory.com/pricing) |
| Warp | Build $20 ($20 of usage at API rates); Max $200 ($200 of usage); Business $50/user, up to 25 seats. Factories: pay-as-you-go at API +20%, Build $20 at API rates. Undated | Factory usage billed separately on inference, compute and agent use. No concurrency cap listed | [Warp pricing](https://www.warp.dev/pricing) |
| Linear | Agents are not billable seats; coding sessions draw on workspace AI credits; no per-session price | No concurrency limit stated. Provider costs separate for third-party agents | [Agents in Linear](https://linear.app/docs/agents-in-linear), [Coding sessions](https://linear.app/docs/coding-sessions) |
| Amp | Pay-as-you-go at provider cost, no markup; Enterprise +50% and $1,000 activation **[2ND, conflicting on free tier and credit expiry]** | 20-orb burst then 1 per 5 min; sleeping orbs cost nothing | [Amp Orbs](https://ampcode.com/manual/orbs), [Amp pricing listing](https://aitoolsatlas.ai/tools/amp-code) |

- Claude Max weekly limits: Anthropic published 2025 estimates of 24–40 h of Opus per week on Max 20x ($200), which are stale **[2ND] [>6mo]**. A May 2026 guide reports about 200 h rising to 300 h of Opus 4.7 on Max 20x under a boost scheduled to expire July 13 2026 **[2ND]**; I could not confirm whether it was extended — [Verdent guide](https://www.verdent.ai/guides/claude-code-limits-doubled-may-2026); [Anthropic support](https://support.anthropic.com/en/articles/11145838)
- A new project runs every thread on Opus at high effort by default, and the coordinating conversation uses tokens of its own — [Projects docs](https://code.claude.com/docs/en/claude-projects.md)
- Cursor ownership and price conflict: SpaceX's $60B acquisition of Cursor is reported as closed, with Aug 14 2026 given as the date **[2ND]**. Cursor's page shows Teams at $30+/user, while one explainer lists a Teams Standard seat at $40 and Premium at $120 **[2ND]** — [Techzine](https://www.techzine.eu/news/devops/142197/spacex-acquires-cursor-for-60-billion/); [SpotDev explainer](https://www.spotdev.co.uk/blog/spacex-super-intelligence-for-uk-business); [Cursor pricing](https://cursor.com/pricing)
- New Copilot Pro, Pro+ and Max sign-ups were reported temporarily paused at times **[2ND]**; check before planning on them — [Copilot pricing roundup](https://www.nocode.mba/articles/github-copilot-pricing)
- Factory limits apply on rolling windows, and Missions pause at the limit unless Extra Usage is on **[2ND, from a competitor's page]** — [Eigent comparison](https://www.eigent.ai/zh-HK/blog/factory-ai-alternative)

### Inferences
- Two pricing families exist. Token-metered plans buy about face value: Copilot Max gives $200 of usage for $100, Warp Max $200 for $200. Subscription pools (Claude, Codex Pro, Cursor's Grok pool) publish no dollar value, so a price for 12 agents cannot be derived from them. It has to be measured.
- Running Claude models through Cursor or Copilot means paying API-rate or token-metered prices. That is a cost increase over a subscription, unless Anthropic's own subscription value is below API value, which is not published.
- The only cross-vendor capacity gain with a subscription model is a Codex Pro or Business pool beside the Claude plan, and it means running different models.

### Gaps
- No published dollar figure for 12 parallel agents on any platform, and no independent cost benchmark found.
- Current official Claude weekly hours: Anthropic publishes no current figures that I found. The real number is on `/usage` for the account.
- Claude Team seat price and Claude Max/Ultra current prices: not fetched.
- Whether Warp Factories' Claude Code harness can run on a Claude subscription rather than an API key.
- Devin's plan-to-concurrency mapping, and Amp's official price page (the sizes page is behind a login).

## What do measured results show: PR merge rates, independent studies, cycle time? What is vendor-claimed and what is independent?

### Takeaway
Independent merge rates exist and disagree widely by method: Codex ranks first or second in every dataset and Devin sits in the lower half, while Copilot swings from 35% to 96% depending on the denominator. None of them measures correctness, and independent evidence shows that review, not coding, is where time goes. I found no vendor-published merge rate and no per-platform cycle time.

### Cited Findings

**PR Arena: live GitHub counts, updated 2026-11-04 06:00 UTC, run by aavetis, open repo `ai-pr-watcher`. Not a vendor, but publisher independence was not checked.** — [PR Arena](https://prarena.ai/)

| Agent | All PRs | Merged | Merged/Ready (site default) | Merged/All (my calculation) |
|---|---|---|---|---|
| OpenAI Codex | 8,774,114 | 7,670,434 | 90.5% | 87.4% |
| Copilot cloud agent | 2,192,578 | 1,584,713 | 95.9% | 72.3% |
| Cursor Agents | 1,894,324 | 1,327,180 | 99.4% | 70.1% |
| Devin | 327,527 | 207,411 | 64.5% | 63.3% |
| Google Jules | 336,924 | 206,171 | 83.7% | 61.2% |
| Codegen | 9,438 | 3,995 | 62.2% | 42.3% |

- Claude Code, Factory, Warp, Linear and Amp have no row on this leaderboard — [PR Arena](https://prarena.ai/)
- The ready-based metric is unstable for draft-first agents: a search snippet of the same page showed Cursor at 100.6%, which cannot be a real success rate. The site says Codex "iterates privately", which produces few drafts — [PR Arena](https://prarena.ai/)
- An older snapshot, about 161 days old (so around late May 2026): Codex 86.5%, Jules 62.6%, Devin 60.9%, Cursor 59.0% **[2ND]** — [Benchmarklist](https://benchmarklist.com/benchmarks/pr_arena/)

**Academic, on the AIDev dataset (independent of vendors; all data is old)**
- Task-level study, MSR 2026, submitted 2026-02-02, data to 2025-08-01 **[>6mo]**, 33,549 PRs in repos with 100+ stars. Mean acceptance across task types: Codex 0.83, Cursor 0.67, Claude 0.66, Devin 0.55, Copilot 0.45. 90.6% of PRs had zero recorded review comments, 98.2% for Codex — [arXiv 2602.02345](https://arxiv.org/html/2602.02345)
- Polytechnique Montréal, submitted 2026-07-23, 9,428 agent PRs among 220,612 closed PRs in 489 Python repos. Humans about 85% each quarter, agents 64–68% with no strong trend. Claude Code 84%, Codex 73%, Devin 43% (estimated). Docs, dependencies and tests above 80%; function implementation and LLM integration below 60% **[2ND: figures from a blog; the abstract carries no numbers]** — [Stowe summary](https://robertstowe.com/agent-pull-requests-merge-at-65-humans-at-85/); [arXiv 2607.21832](https://arxiv.org/abs/2607.21832)
- Full AIDev: humans 76.8%, Codex 64%, Claude Code 52.5%, Cursor 51.4%, Devin 49%, Copilot 35% **[2ND] [>6mo]** — [Emergent Mind](https://emergentmind.com/topics/aidev-dataset)
- Merge conflicts, data Dec 2024–Jul 2025 **[>6mo]**, 716 replayed three-way merges: same-agent pairs in a repo conflict 19.8% (CI 16.8–23.2), different-agent pairs 41.7% (CI 33.1–50.9) **[2ND]** — [Vaughan summary of arXiv 2607.04697](https://codex.danielvaughan.com/2026/07/28/agent-pr-merge-conflicts-concurrent-coding-agents-codex-cli-worktree-isolation-coordination-defence/)

**Cycle time and review load**
- He et al., 802 developers, 196,212 PRs, Jan 2024–Apr 2026, one enterprise with a 2x mandate. PR throughput rose about 12% when developers started using AI; the target was reached in the tenth month, and at most one-fifth of the increase came from extra working days — [arXiv 2607.01904, revised 2026-10-27](https://arxiv.org/abs/2607.01904). The latency premium sits in the first-human-review-to-merge phase, and coding time is statistically indistinguishable between AI and human PRs — [PDF, via search summary](https://arxiv.org/pdf/2607.01904)
- Chen & Stratton, Harvard job-market working paper, not peer reviewed, 718 firms, Jellyfish data: agent adoption linked to +30% lines, +23% PRs, no measurable gain in firm-level shipped output, time to merge +49%, review comments +35% **[2ND, paper not opened; data from a vendor; observational]** — [ComplexDiscovery](https://complexdiscovery.com/?p=68865); [Let's Data Science](https://letsdatascience.com/news/harvard-study-finds-ai-coding-agents-raise-code-volume-not-o-ea78729b). One summary gives a 7.03-day baseline and +3.45 days — [Dromeas](https://dromeas.ai/blog/ai-coding-agents-code-review-bottleneck)
- Faros 2026: median first-review wait +156.6%, time in review +441.5%, between each team's high and low AI quarters. LinearB 2026: P75 pickup 1,055 min for agentic PRs against 201 min unassisted. Both **[CLAIM: vendors selling engineering analytics] [2ND]** — [Majestic Labs](https://majesticlabs.dev/blog/202610/ai-code-review-verification-stack)

**Vendor claims**
- Cursor: "merge-ready PRs" and unlimited parallel agents **[CLAIM]** — [Cursor docs](https://cursor.com/docs/cloud-agent). The pages read for the other vendors published no merge-rate figure of their own.

### Inferences
- Rank order holds in part: Codex is first or second in every dataset, and Devin is in the lower half of each (lowest on Merged/Ready and in the Montréal study, but above Jules on Merged/All and above Copilot in both AIDev cuts). Copilot's rank does not hold (35% to 96%): it tracks the denominator and the period.
- Merge rate here is weak as a quality signal for a small team. Most PRs had no recorded comment, and the datasets do not separate owner self-merge from independent review. PR Arena counts every public repo and has no star filter that I could see, while the academic sets filter by stars.
- Claude Code has no live number on PR Arena, and its academic numbers range from 52.5% to 84%. A switch from Claude Code to any platform therefore cannot be justified by these numbers.
- The review bottleneck findings apply directly: with one technical reviewer, 12 agents' output is limited by review capacity whichever platform runs them.

### Gaps
- No per-platform cycle-time data from an independent source.
- No published data for Factory, Warp, Linear coding sessions or Amp.
- Private-repo behaviour: PR Arena and AIDev are public GitHub only. Results "may not generalize to proprietary software" — [arXiv 2602.02345](https://arxiv.org/html/2602.02345)
- A headline claiming these agents "cut PR cycle time 30%" comes from a consultancy and was not read — [CPI Consulting](https://www.cloudproinc.com.au/index.php/2026/10/12/copilot-codex-claude-code-and-github-agents-cut-pr-cycle-time-30/)
- Chen & Stratton and Faros primary documents were not opened.

## Can they reach private infrastructure such as Tailscale hosts and self-hosted servers, and what about data residency?

### Takeaway
Codex cloud and Cursor document Tailscale for their hosted VMs. Copilot, Devin, Warp, Cursor and Claude offer own-machine execution, each with plan conditions. I found no platform offering EU pinning of agent execution at this company's size; execution on your own host keeps checkouts local but still sends code context to the vendor.

### Cited Findings

| Platform | Private network | Own compute | EU / residency |
|---|---|---|---|
| Claude Code | Anthropic VMs: access levels None, Trusted, Full, Custom; the environments page does not mention Tailscale or VPN (text search). For an "API behind your VPN", the docs point to a thread on your own computer via Remote Control — [Environments](https://code.claude.com/docs/en/cloud-environments.md), [Projects](https://code.claude.com/docs/en/claude-projects.md) | Self-hosted environments: public beta, **Team and Enterprise only**. Checkouts stay local; conversation including tool results goes to Anthropic — [Self-hosted](https://code.claude.com/docs/en/self-hosted-environments) | No VM region on the pages read. EU-only processing not on Anthropic's API as of Oct 2026, only via Bedrock/Google **[2ND]** — [Compound Law](https://compound.law/en-DE/tools/claude-code-gdpr/). Cloud sessions need a claude.ai account, not third-party providers — [Cloud docs](https://code.claude.com/docs/en/claude-code-on-the-web) |
| Codex | Tailscale "currently the supported VPN provider": reusable + ephemeral auth keys, private DNS, IPv4 subnet routes — [Cloud environments](https://learn.chatgpt.com/docs/environments/cloud-environments) | Local CLI/app; remote connections page exists, not read | Residency controls listed for Enterprise and Edu — [Pricing](https://learn.chatgpt.com/docs/pricing). Covers "eligible content and supported workloads, regions" — [Admin guide](https://developers.openai.com/codex/enterprise/admin-setup). No EU pin for cloud tasks found |
| Cursor | Tailscale in userspace networking mode only (default mode does not work); Cloudflare Tunnel also documented — [Setup](https://cursor.com/docs/cloud-agent/setup) | My Machines with personal login; Team Pools Enterprise-only; Linux supported. File contents, terminal output and diffs go to Cursor during runs — [Self-hosted](https://cursor.com/docs/cloud-agents/self-hosted) | No region on the pages read |
| Devin | Outposts: workers need outbound HTTPS only — [Devin docs](https://docs.devin.ai/llms-full.txt) | Outposts; plan availability not confirmed. VPC / dedicated deployment Enterprise only — [Pricing](https://devin.ai/pricing) | Not found in the part read |
| Copilot | Org owners can force Actions-based sessions onto self-hosted runners "that have access to internal resources" — [Configure runners](https://docs.github.com/en/copilot/how-tos/administer-copilot/manage-for-organization/configure-runner-for-coding-agent) | Self-hosted runners on Actions-based sessions only, not sandboxes; ephemeral runners recommended; local devices via Mission Control — [About](https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent), [Changelog](https://github.blog/changelog/2026-10-28-work-from-anywhere-with-a-new-connected-copilot-cloud-experience/) | Not found. Sandbox chat data "retained for the life of the account"; Actions session data 28 days — [About](https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent) |
| Factory | Not found | Droid Computers are Factory-managed; on-premise at Enterprise — [Pricing](https://factory.com/pricing) | Not found |
| Warp | Via own worker | Docker, Kubernetes, Direct and Command backends documented — [Self-hosting](https://docs.warp.dev/agent-platform/cloud-agents/self-hosting/); the pricing page lists self-hosted workers at Enterprise — [Pricing](https://www.warp.dev/pricing) | Not mentioned; ZDR with contracted LLM providers and SOC 2 stated **[CLAIM]** — [Pricing](https://www.warp.dev/pricing) |
| Linear | Only IP allow-list guidance; credentials via environment secrets, visible to teammates who can run sessions there — [Coding sessions](https://linear.app/docs/coding-sessions) | None | EU workspace region selectable since May 2024 **[>6mo] [mirror of changelog]** — [Linear changelog mirror](https://linear-web.pages.dev/changelog/2024-05-23-european-union-data-hosting). Linear "can't speak to" third-party agent providers — [Agents in Linear](https://linear.app/docs/agents-in-linear) |
| Amp | Not on the page read | "Self-Hosted" listed under Orbs, content not read — [Amp manual](https://ampcode.com/manual) | "Minimal Data Retention" listed under Enterprise; zero retention at Enterprise **[2ND]** — [Amp listing](https://aitoolsatlas.ai/tools/amp-code) |
| Jules | Moot: shutting down | | |

**Anthropic terms that matter for client data**
- Max and Ultra are Consumer plans: training is a user setting, with 5-year retention if on and 30-day if off. Team, Enterprise and API are Commercial: no training on code or prompts by default, 30-day standard retention, ZDR on qualified Enterprise only — [Data usage](https://code.claude.com/docs/en/data-usage.md)
- ZDR organizations cannot use cloud sessions or self-hosted environments at all — [Cloud docs](https://code.claude.com/docs/en/claude-code-on-the-web); [Self-hosted](https://code.claude.com/docs/en/self-hosted-environments)
- In Anthropic-hosted sessions GitHub credentials stay encrypted server-side and all outbound traffic goes through a proxy for audit logging — [Data usage](https://code.claude.com/docs/en/data-usage.md)
- Auto-fix replies on PRs post under your GitHub username, and can trigger `issue_comment` automation, including deploys — [Cloud docs](https://code.claude.com/docs/en/claude-code-on-the-web). Relevant to any self-hosted CI runner triggered by comments.

### Inferences
- **The Claude plan split blocks the obvious route.** Projects exist on Max, Pro and Ultra but not Team or Enterprise. Self-hosted environments exist on Team and Enterprise but not Max. So no single Anthropic plan offers both the coordinator and the runners. A Max account gets the coordinator, reaching private hosts only through threads on a machine that stays awake; it also stays on Consumer terms, which matters for client-data repos.
- Self-hosted CI runners are not automatically reusable as agent compute. Copilot alone among the ten uses GitHub Actions runners directly, and with the 59-minute cap on those sessions. Claude's and Warp's runners are separate processes that resemble CI runners.
- "Self-hosted" on any of these does not remove the US-vendor data flow. For client repos the decision is about contract terms and what leaves the machine, and a local orchestrator has the same inference exposure on the same terms.

### Gaps
- Actual VM regions for Claude cloud, Codex cloud, Cursor, Copilot sandboxes, Devin, Factory, Warp and Amp: no primary source found. Vendor trust centers and DPAs were not read.
- Whether Tailscale can be installed by a setup script in an Anthropic VM: undocumented on the pages read, untested.
- Whether Consumer-terms Max is acceptable under the company's client contracts is a legal question outside this research. Anthropic's own consumer terms and DPA were not read.

## Could a commercial platform replace the home-grown orchestrator for this company?

### Takeaway
Not outright, as of November 2026. No platform replaces the dependency graph and merge sequencing, and Claude-based platforms do not relieve the weekly cap. A partial substitution is realistic: Claude Projects for independent task streams, or Codex cloud as a second capacity pool that reaches the tailnet.

### Cited Findings
- Anthropic's own guide sends work where every task needs your machine to local sessions or agent view rather than Projects — [Projects docs](https://code.claude.com/docs/en/claude-projects.md)
- Anthropic's docs note that most teams are better served by hosted environments, and that self-hosting means you build the runner image and operate the fleet — [Self-hosted](https://code.claude.com/docs/en/self-hosted-environments)
- Jules is eliminated by its Dec 31 2026 wind-down — [Jules changelog](https://jules.google/docs/changelog/)

### Inferences

Fit against the stated requirements (my judgement from the sections above):

| Candidate | Fit | Main reason for | Main reason against |
|---|---|---|---|
| Claude Projects (Max) | Partial, closest in workflow | Same models, plan and GitHub flow; overview, waiting-on-you state, auto-fix; no extra subscription | Beta with gradual rollout; same weekly cap, faster burn; no enforced graph; conflicts not automatic; no private network; repo skills and permission rules not loaded; Consumer terms |
| Codex cloud (Pro or Business) | Partial, best complement | Official Tailscale; separate quota; highest volume and consistently high merge rates; Business has commercial workspace features | Different models and config; no dependency handling documented; EU residency only at Enterprise |
| Factory Missions | Worth a small trial | Closest documented concept: orchestrator, workers, validators, milestones | No independent results; ordering unverified; one corruption report |
| Warp Oz/Factories | Interesting as a harness | Runs Claude Code and Codex; Linear trigger; concurrency flag | Self-hosted workers at Enterprise per the pricing page; no results data |
| Copilot cloud agent | Good for bounded tickets | Uses self-hosted runners, firewall, strict gates | Requester's approval does not count where approvals are required; 59-minute cap on runner sessions; token metering |
| Cursor | Technically capable | Tailscale, self-hosted machines on Linux | Claude only at API price; ownership changed in 2026; pricing in flux |
| Devin | Weak | Teams pricing, Outposts | Lower-half merge rates in every dataset read, lowest on PR Arena's Merged/Ready and in the Montréal study |
| Linear | A complement, not a replacement | EU workspace, delegation, holds tickets | Executes nothing beyond coding sessions; no documented blocker handling |
| Amp | Not a fit at this scale without support | Per-thread machines | 20-orb burst then one per 5 minutes is workable, but no results, pricing unverified |
| Jules | Eliminated | | Shutting down |

- The evidence supports keeping a thin local layer for graph, merge order and escalation, while treating platforms as interchangeable execution backends. This is consistent with PR-level results, where review capacity is the limit whichever backend runs.
- The cheapest informative test is to route independent tickets from non-client repos through a Codex pool and Projects for a week, and compare merged PRs per unit of human review. No published data answers this for a single-reviewer company.

### Gaps
- No case study was found of a company this small replacing an orchestrator with one of these platforms. Engineering blogs of users were not found in the searches run; a dedicated search is still open.
- Reliability at 12 concurrent sessions on any platform: no measurements found. Status history not reviewed.
- Antigravity, Jules' successor, was outside the candidate list and not researched.
