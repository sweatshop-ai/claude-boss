# Hoe de boss werkt: één Claude-sessie die een team van worker-sessies aanstuurt

**Over:** de plugin `claude-boss` (repo [sweatshop-ai/claude-boss](https://github.com/sweatshop-ai/claude-boss), checkout `/home/tiroir/Projects/boss-plugin`)
**Bron:** [README.md](file:///home/tiroir/Projects/boss-plugin/README.md), [CONTEXT.md](file:///home/tiroir/Projects/boss-plugin/CONTEXT.md), [skills/boss/SKILL.md](file:///home/tiroir/Projects/boss-plugin/skills/boss/SKILL.md), [skills/boss/policy.py](file:///home/tiroir/Projects/boss-plugin/skills/boss/policy.py), [hooks/hooks.json](file:///home/tiroir/Projects/boss-plugin/hooks/hooks.json), de twee routines in [routines/](file:///home/tiroir/Projects/boss-plugin/routines)
**Stand:** commit `28b4cfb`, 2026-10-28

Deze pagina legt in acht schema's uit wat een boss is, hoe hij start, hoe werk van hem naar een worker en terug gaat, en wat er gebeurt als hij stil dreigt te vallen. Na het lezen weet je welk onderdeel wat doet en waarom het er is.

## Het geheel in één beeld: jij, de boss, de workers en wat op schijf staat

Een boss is een gewone Claude-sessie in tmux die zichzelf als boss registreert. Hij schrijft zelf geen code: elk stuk werk gaat naar een **worker**, een volledige Claude-sessie in een eigen tmux-pane. Alles wat moet blijven bestaan staat op schijf, niet in iemands context.

```mermaid
flowchart TD
  OWNER(["Thierry (de owner)"])
  BOSS["Boss<br/>fable, effort high, compacteert op 450k<br/>schrijft zelf geen code"]
  WORKERS["Workers A, B, C ... (tot 12)<br/>elk een eigen Claude-sessie in een eigen tmux-pane"]
  DISK[("~/.claude/pm/<br/>track.goal.md: het objectief<br/>track.md: de tracker, max 15 KB<br/>.boss-sessions/id: 'dit is een boss'")]
  TIMERS["systemd-timers, zonder Claude<br/>boss-ladder (elke 5 min)<br/>boss-workers-watch (elke minuut)"]
  SLACK[["Slack #claude-ops"]]

  OWNER -->|"uitkomst in één zin"| BOSS
  BOSS -->|"AskUserQuestion: de chime"| OWNER
  BOSS -->|"SendMessage: dispatch<br/>tmux: spawn, restart"| WORKERS
  WORKERS -->|"SendMessage: klaar / geblokkeerd"| BOSS
  OWNER -.->|"typt ook direct in een pane"| WORKERS
  BOSS <-->|"leest en schrijft"| DISK
  TIMERS -->|"leest blockers en panes"| DISK
  TIMERS --> SLACK
```

Drie dingen die het schema laat zien:

- **Twee kanalen, strikt gescheiden.** Gesprekken (dispatch, vragen, rapporten) lopen via `SendMessage`. tmux dient alleen om panes te starten, herstarten en stoppen; `tmux send-keys` wordt nooit voor een gesprek gebruikt.
- **De toestand leeft op schijf.** De tracker zegt *wat er gebeurt*, het objectief zegt *waarvoor de boss er is en wanneer hij klaar is*. Beide overleven een compactie of een nieuwe boss.
- **Twee timers draaien buiten Claude.** Ze werken ook als de boss zelf vastloopt op een API-fout.

## Wanneer je een boss gebruikt en wanneer subagents genoeg zijn

Het verschil is levensduur, niet intelligentie. Een subagent leeft binnen één beurt van je sessie; een boss leeft dagen boven meerdere sessies.

```mermaid
flowchart TD
  Q1{"Past het werk in<br/>één beurt van je sessie?"}
  Q1 -->|ja| Q2{"Moeten de delen<br/>met elkaar praten?"}
  Q2 -->|nee| SUB["Subagents"]
  Q2 -->|ja| TEAM["Agent teams"]
  Q1 -->|nee| Q3{"Een ticketgraaf met afhankelijkheden,<br/>meerdere repo's, uren of dagen,<br/>blockers bij mensen?"}
  Q3 -->|nee| ONE["Eén sessie met een handoff"]
  Q3 -->|ja| BOSS["Een boss met workers"]
  BOSS --> SA["waarvan de workers zelf subagents<br/>gebruiken voor het mechanische werk"]
```

## Hoe een boss opstart: de vier vaste stappen

Thierry start een boss met `boss-start [track]` in tmux en typt `/boss`. Daarna doet de boss vier dingen voor hij iets uitdeelt.

```mermaid
sequenceDiagram
  autonumber
  actor T as Thierry
  participant B as Boss
  participant D as ~/.claude/pm/
  participant R as Tweede model<br/>(Codex, anders Opus/Fable)
  T->>B: boss-start track, dan /boss
  B->>D: boss-marker register<br/>(schrijft .boss-sessions/id, hooks gaan aan)
  B->>D: boss-tracker show track (of init)<br/>boss-marker register track
  B->>D: boss-goal init track, invullen uit Thierry's zin
  B->>D: boss-goal check (lint)
  B->>R: boss-goal review: wat ontbreekt er?
  R-->>B: COMPLETE / INCOMPLETE + MISSING-regels
  B->>R: boss-goal premortem (op de achtergrond)
  R-->>B: R1 ... R25: hoe kan dit mislukken
  B->>D: elk risico afgedekt door een Done-when,<br/>Constraint of Pause-when regel
  B->>B: boss-lifecycle.sh list --mine, dan list
  B-->>T: rapport: gevonden risico's en hun dekking<br/>(geen vraag, gewoon een bericht)
```

Het objectief heeft vaste velden. Het belangrijkste is **Done when**: controles die iemand anders kan uitvoeren, bij voorkeur verankerd aan GitHub (`gh:owner/repo#39 merged`, `checks:owner/repo@main green`), zodat `boss-goal verify` ze zonder mening kan afvinken.

| Veld | Wat het beslist |
|---|---|
| Outcome | één zin: hoe de wereld eruitziet als de track af is |
| Done when | de controles die dat vaststellen |
| Deliverables | wat er opgeleverd wordt en waar |
| Constraints | wat deze track niet mag doen |
| Pause when | wat echt Thierry nodig heeft |
| Tickets | optioneel: de ticketgraaf; dan vervangt de frontier de Next-lijst |
| Next | wat een vrije worker krijgt zonder dat iemand iets vraagt, altijd drie diep |

## De dispatch-cyclus: van ticket naar worker en terug

Eén taak, één verse sessie. Een worker die klaar is schrijft een handoff, pusht, en wordt herstart met dezelfde naam en dezelfde pane, zodat de volgende taak bij ongeveer 30k context begint in plaats van waar de vorige eindigde.

```mermaid
sequenceDiagram
  autonumber
  participant B as Boss
  participant F as frontier.py<br/>(ticketgraaf)
  participant W as Worker
  participant G as GitHub / CI
  participant C as Codex
  B->>F: welke tickets zijn nu vrij?
  F-->>B: frontier: niet klaar, niet geclaimd,<br/>alle blockers klaar
  B->>F: claim ticket NN voor worker
  B->>W: SendMessage (notify_when_idle: true)<br/>"Boss dispatch from ..., track ..."<br/>taak, pad, branch, rapportagecontract
  W->>W: werkt op eigen branch of worktree,<br/>draait alleen de geraakte testbestanden
  W->>G: push, PR
  G-->>W: CI draait de volledige suite op t-compute
  W->>C: Codex review op de PR (max 3 rondes)
  C-->>W: GO
  W->>W: handoff-naam-datum.md, commit, push
  W-->>B: SendMessage: klaar
  B->>B: tracker bijwerken, git-checks,<br/>handoff op schijf?
  B->>W: boss-lifecycle.sh restart --require-idle
  B->>F: boss-goal check: wat is nu vrijgekomen?
  Note over B,W: volgende ticket naar dezelfde (verse) worker
```

Elke dispatch eindigt met hetzelfde **rapportagecontract**: rapporteer aan de boss als je klaar of geblokkeerd bent, ook als Thierry je intussen iets anders gaf. Zonder dat zegt een worker het alleen tegen wie het laatst sprak, en voor de boss is het werk dan onzichtbaar af.

## Wanneer een worker te vol raakt: de contextgrenzen

Een sessie betaalt bij elke beurt voor haar hele context, en een model wordt slechter naarmate die volloopt. Daarom kijkt de boss bij elke `list` naar de CTX-kolom. De getallen staan in [policy.py](file:///home/tiroir/Projects/boss-plugin/skills/boss/policy.py).

```mermaid
stateDiagram-v2
  [*] --> Vers: spawn of restart (~30k)
  Vers --> Bezig: dispatch
  Bezig --> CTX_SPLIT: context ≥ 150k
  CTX_SPLIT --> Handoff: boss vraagt een grens<br/>(commit, groene test)
  Bezig --> CTX_OVER: context ≥ 250k
  CTX_OVER --> Handoff: grens nu, achterstallig
  Bezig --> Handoff: taak klaar
  Handoff --> Vers: restart, zelfde naam en pane,<br/>rest van de taak met de handoff als input
```

| Signaal | Rol | Drempel | Wat de boss doet |
|---|---|---|---|
| `CTX-SPLIT` | worker | 150k context | vraagt een handoff bij de volgende natuurlijke grens |
| `CTX-OVER` | worker | 250k context | vraagt die grens nu |
| `heavy` | beide | 60k kosten per beurt | taak liep lang, zelfde remedie |
| `RECYCLE` | beide | 90k kosten per beurt | idem |
| `CTX-EVAL` / `CTX-RESTART` | boss | 400k / 500k | geen herstart: de boss compacteert op 450k, een hook geeft hem de tracker terug |

De boss herstart zichzelf nooit. Zijn duurzame toestand is de tracker, dus een compactie kost hem weinig. Een worker houdt dingen vast die nergens anders staan (een diagnose, een half plan), daarom krijgt die een handoff en een verse sessie.

## De vier hook-scripts: wat ze tegenhouden

Het moeilijke is niet uitdelen maar een coördinator die ongemerkt ophoudt met coördineren. Elke hook komt uit een gemeten incident. Ze stoppen meteen als de sessie geen boss is, dus een gewone sessie betaalt alleen een process spawn.

| Hook | Moment | Wat hij vangt |
|---|---|---|
| `boss-guard.py` | PreToolUse | de boss die zelf gaat implementeren; zegt het één keer en telt daarna |
| `boss-pulse.py` | Stop | een boss die stil wordt met vrije workers, een achterstallige escalatie of een blocker die hij nooit voorlegde |
| `boss-compact.py` | PreCompact en SessionStart(compact) | geeft de tracker terug na een autocompactie |
| `boss-reap.py` | SessionEnd | per-sessie-toestand die zijn sessie overleeft |

De belangrijkste is de **pulse**. Op het moment dat de boss zijn beurt wil beëindigen, beslist hij of dat mag:

```mermaid
flowchart TD
  S(["Boss wil zijn beurt beëindigen<br/>(Stop-hook)"]) --> A{"Is deze sessie<br/>een boss?"}
  A -->|nee| QUIET["stil: beurt eindigt"]
  A -->|ja| B{"Objectief nog OPEN?"}
  B -->|"nee: met of paused"| QUIET
  B -->|ja| C{"Achtergrondwerk<br/>van de boss loopt nog?"}
  C -->|ja| QUIET
  C -->|nee| D{"Rate limit bereikt?<br/>(1/min, 12/uur)"}
  D -->|ja| QUIET
  D -->|nee| E{"Iets te doen?<br/>vrije worker, vrije tickets,<br/>escalatie-rung verlopen,<br/>blocker nooit voorgelegd"}
  E -->|nee| QUIET
  E -->|ja| ACT["beurt gaat door met de opdracht:<br/>ask, fix-graph, dispatch-ready,<br/>spawn n, dispatch-next, run-rung n"]
  ACT --> DO["de boss handelt:<br/>dispatchen, of in één regel<br/>zeggen waarom een worker geparkeerd is"]
```

Een boss waarvan het hele team bezig is, heeft niets te doen, en dan zwijgt de pulse. Dat is de bedoeling.

## Als iets op Thierry wacht: de escalatieladder

Een blocker die op Thierry wacht produceert geen enkel event, dus wachten is precies het verkeerde gedrag. De boss zet een marker op de blocker-regel in de tracker, en vanaf dat moment klimt een ladder, ook zonder dat de boss wakker is.

```mermaid
flowchart LR
  T0["T+0<br/>blocker gemeld,<br/>AskUserQuestion: chime"] --> R5["T+5<br/>boss-alert"]
  R5 --> R15["T+15<br/>aandringen"]
  R15 --> R30["T+30"]
  R30 --> R60["T+60"]
  R60 --> R120["T+120"]
  R120 --> REP["daarna elke 120 min"]
  REP --> STOP["T+24 uur<br/>meldt het één keer en stopt"]
```

- **De marker** staat op de regel zelf: `[ladder id=… t0=… last=… next=… ask="…"]`. `next` is de poort: niets wordt gepost voor `now >= next`. Wie `next` naar voren schuift, houdt de ladder vast zonder `t0` te verliezen.
- **`boss-ladder`** (systemd, elke 5 minuten) leest die markers en post de verlopen rung naar Slack. Geen boss, geen LLM: het is rekenwerk op twee tijdstempels.
- **Intussen** deelt de boss al het werk uit dat niet van het antwoord afhangt.
- **Nooit omzeilen**: de boss vraagt nooit een andere worker om een commando uit te voeren dat geweigerd werd. Dat zou een permissiebeslissing witwassen.

## De blinde vlek die buiten Claude bewaakt wordt

Een worker of boss die vastloopt op een API-fout stuurt geen bericht en wordt niet idle, dus niets maakt de boss wakker. Vaak hangt de boss zelf op dezelfde fout. Daarom draait `boss-workers-watch` elke minuut in pure bash, zonder Claude, en leest de laatste 40 regels van elke pane.

| Toestand | Wat hij ziet | Alarm na |
|---|---|---|
| `api-error` | een foutbanner, niet aan het herproberen | 2 minuten |
| `api-retrying` | `Retrying in Ns…` | 5 minuten |
| `permission-prompt` | een permissievenster dat niemand beantwoordt | 2 minuten |
| `frozen` | `esc to interrupt` maar de pane verandert niet | 3 minuten |
| `at-shell` | een worker-pane terug op een kale shell | 2 minuten |

Hij meldt eerst via `notify-send` (werkt ook zonder internet) en dan in Slack #claude-ops, één keer per pane en toestand, met een herstelmelding als het voorbij is. Hij is alleen-lezen: herstellen blijft het werk van de boss, met goedkeuring.

## Wat de boss wel en niet zelf mag

De boss coördineert. Hij mag alleen zijn eigen gereedschap draaien (`boss-lifecycle.sh`, `boss-tracker`, `boss-goal`, `boss-alert`, alleen-lezen `gh`, bestanden onder `pm/`). Voor één schrijfactie die de missie nodig heeft (een PR-commentaar, een PR aanmaken, een herstart) gebruikt hij `boss-run`:

```mermaid
flowchart LR
  I["boss-run --why 'doel' -- commando"] --> H{"Op de harde lijst?<br/>(ingebouwd + boss-hard-rules.tsv)"}
  H -->|ja| REF["geweigerd, geen reviewer gezien"]
  H -->|nee| CX["Codex leest doel en commando"]
  CX -->|geen antwoord| OP["Opus als fallback"]
  CX --> V{"VERDICT"}
  OP --> V
  V -->|APPROVE| RUN["commando wordt uitgevoerd"]
  V -->|REJECT| ESC["definitief: naar Thierry<br/>met de reden"]
```

Wat altijd bij Thierry blijft: een wachtwoord, een browser-login, Cloudflare, een GitHub-token, een aankoop. Al het andere werk dat op een al vrijgegeven host gebeurt (een gefaseerde wijziging met rollback, een merge na Codex GO waar niets deployt, een herstart van een worker met handoff op schijf) beslist de boss zelf en meldt het achteraf.
