# Agentview: live zicht op tickets en objectives bij achtergrond-workers (voorstel, 3 december 2026)

Sinds claude-boss 0.39.9 start `spawn` standaard een achtergrond-worker (`claude --bg`), zonder
tmux-pane. Agentview toont voor zulke workers niet op welke objective of ticket ze werken, en het
goal-graph krijgt geen tekens (🔨 🧪 🔍). Dit document beschrijft de oorzaak, zoals vastgesteld in
de code, en stelt een oplossing in twee kleine stappen voor, met de bijhorende tests.

## Samenvatting

- **Oorzaak:** agentview herkent een worker van een track alleen via de tmux-pane (de sessienaam
  `boss-<track>` en de stempel `@boss_pane`) of via de Roster-tabel in de tracker. Een
  achtergrond-worker heeft geen pane en spawn schrijft geen Roster-rij, dus hij valt buiten de
  `crew` van de track. Zonder crew: geen rij in `worked`, geen tekens, `/api/signs` leeg.
- **Voorstel:** agentview leest twee bronnen die al bestaan en die claude-boss al bijhoudt:
  1. het worker-register `pm/<track>.bg-workers` (wie bij welke track hoort), als tegenhanger van
     `@boss_pane`;
  2. de regel `**Claimed by:**` in elk ticket (wie aan welk ticket werkt), als tweede manier om een
     worker op een objective-rij te plaatsen.
- **Resultaat:** elke worker, met of zonder pane, staat live op de rij van de objective en het
  ticket waaraan hij werkt, met zijn teken. Het goal-graph van claude-boss krijgt de tekens
  automatisch terug, omdat het `/api/signs` leest.
- **Omvang:** alleen agentview (`projects.py`, `fleet.py`, `objectives.py`), geen wijziging in
  claude-boss. Twee tickets, elk met fixture-tests.

## Huidige werking

Agentview beslist in drie stappen wat een track-kaart toont.

| Stap | Functie | Bronnen vandaag | Achtergrond-worker |
|---|---|---|---|
| 1. Welke kolom (track) | `projects._worker_track` | tmux-sessie `boss-<track>`, dan de boss die hem een bericht stuurde (`team`), dan de Roster-tabel | Geen pane. Alleen in de kolom als de boss hem na de spawn een bericht stuurde of de tabel hem noemt |
| 2. Wie is crew | `fleet._crew` → `objectives.workers` | Roster-tabel (taakcel), of de pane-stempel `@boss_pane` van een boss van de track | Geen stempel. Alleen crew als de tabel hem noemt |
| 3. Op welke rij | `objectives.rows` | een `feature/NN`-verwijzing in de taaktekst van de crew | Zonder crew geen taak, dus geen rij |

De tekens volgen uit stap 2: `busy_names`, `watching_names` en `reviewing_names` tellen alleen
namen in `crew` (`/home/tiroir/Projects/agentview/objectives.py:165-185`). `/api/signs` geeft
daarom `{}` voor een track met alleen achtergrond-workers.

Wat er al wel is:

- Agentview ziet achtergrond-sessies: het register-record heeft `kind: "bg"` en een `jobId`, de
  sessierij draagt `id` (de session id) en `kind` (`providers/claude.py:1158-1162`).
- claude-boss schrijft bij elke spawn een rij in `~/.claude/pm/<track>.bg-workers` (JSON per regel:
  `sid`, `jobId`, `name`, `cwd`, `model`, `role`, `spawned_at`). Ticket headless-workers/01 maakte
  dit register uitdrukkelijk de vervanger van `@boss_pane` voor achtergrond-workers; claude-boss
  zelf (`fleet.py`) gebruikt het al zo. Agentview leest het niet.
- Elke worker zet bij de start van een ticket `**Claimed by:** <naam> <datum>` bovenaan het
  ticketbestand (SKILL.md, claim-protocol). Agentview leest al `Status` en `Blocked by` uit diezelfde
  kop (`objectives._ticket`), maar niet `Claimed by`. Het goal-graph van claude-boss leest de claim
  wel (`goal_graph._worker`).

## Voorstel

### Stap 1: het worker-register als tegenhanger van de pane-stempel

Agentview leest per lopende track `pm/<track>.bg-workers` (via het bestaande `projects.pm_dir()`,
met dezelfde `regular()`-controle als voor de tracker) en bouwt `{session id: (track, naam)}`.

- **Kolom:** in `_worker_track` krijgt een sessie met `kind == "bg"` waarvan de `id` in het register
  van een lopende track staat, die track. Dit komt op dezelfde plaats als de tmux-sessie: het is
  het sterkste bewijs, want spawn schreef het voor precies deze sessie.
- **Crew:** in `objectives.workers` telt een registerrij als een stempel: de worker is crew, met
  `_own_words(m)` als taak wanneer de Roster-tabel geen cel heeft. Een cel die `idle` zegt, wint
  zoals nu.
- **Sleutel is de session id, niet de naam.** Een rij waarvan de sessie niet meer leeft, telt niet
  (de sessie is er niet). Namen worden niet hergebruikt (headless-workers/30), maar de id maakt
  het ook zonder die regel sluitend.

Na stap 1 staat elke achtergrond-worker op de juiste kaart, heeft hij zijn teken, en vult
`/api/signs` zich. Hij staat op een objective-rij als zijn eigen laatste regel een `feature/NN`
noemt; anders in de lijst "elsewhere" met naam en regel.

### Stap 2: de ticketclaim plaatst de worker op de rij

`objectives._ticket` leest ook `Claimed by` (eerste woord = naam, zoals `goal_graph._worker`). In
`objectives.rows` krijgt een open ticket als workers: de crew die het in de taaktekst noemt
**plus** de geclaimde naam, als die naam in de crew staat.

- Dit plaatst workers op basis van wat de worker zelf vastlegt bij de start van een ticket, niet
  op basis van de toevallige formulering van zijn laatste regel of van een handgeschreven tabelcel.
  Het werkt voor pane-workers en achtergrond-workers.
- Een claim van een gesloten ticket (`done`, `resolved`, `wontfix`) plaatst niemand. Een claim door
  een naam die niet in de crew staat (de worker is gestopt), plaatst niemand. Zo blijft een oude
  claim geen werk tonen.
- Ook het claim-commit-formaat (`headless-workers 34: claimed (Otilia)`) speelt dan geen rol: de
  REF-regex vraagt `feature/NN` met schuine streep, die vorm komt in een regel als "headless-workers
  34" niet voor.

### Optioneel, na stap 2: de ticketverwijzing op de tegel

Op de werkerstegel naast de naam een klein label `headless-workers/34` (de geclaimde, open
tickets van die worker). Zo is ook buiten de track-kaart, bijvoorbeeld op de telefoon, te zien
waaraan iemand werkt. Dit is een weergavekeuze en hoeft niet mee in de eerste levering.

## Overwogen alternatieven

| Alternatief | Waarom niet |
|---|---|
| claude-boss schrijft bij spawn een rij in de Roster-tabel | De tabel is handwerk en de zwakste bron (de code zegt dat zelf: niemand haalt een gestopte worker er tijdig af). Het dupliceert het register en laat stap 3 (welke rij) onopgelost |
| Agentview roept `fleet.py` van claude-boss aan | Koppelt twee repo's op code in plaats van op een bestandscontract. Het register is al het contract, zoals `signs-url` dat in de andere richting is |
| Achtergrond-workers een pseudo-pane of tmux-stempel geven | Gaat tegen het ontwerp van headless-workers in (geen pane is de bedoeling) en lost de ticketplaatsing niet op |

## Tickets

Voorgesteld in de track headless-workers, die al agentview-tickets bevat (22, 27, 28).

| Ticket | Inhoud | Klaar wanneer |
|---|---|---|
| 35: agentview leest het achtergrond-register | Stap 1: `_worker_track` en `objectives.workers` gebruiken `pm/<track>.bg-workers` per session id | Fixture: een `bg`-sessie in het register van een lopende track staat in die kolom, is crew, en geeft een teken in `/api/signs`; een `bg`-sessie buiten het register niet; een registerrij zonder levende sessie telt niet |
| 36: de ticketclaim plaatst workers op rijen | Stap 2: `Claimed by` in `_ticket`, plaatsing in `rows` voor open tickets en crew-namen | Fixture: een worker zonder `feature/NN` in zijn taak staat op de rij van zijn geclaimde open ticket; een claim op een gesloten ticket of door een niet-crew-naam plaatst niemand; pane-workers gedragen zich zoals voorheen |

Beide in de agentview-repo (`/home/tiroir/Projects/agentview`, tak `dev`). De tests zijn
unit-fixtures in `tests/`, geen browsertests.

## Niet geverifieerd

- **Live controle.** De enige achtergrond-worker in een register, Hassan (`sheaf-763`), was bij het
  onderzoek al gestopt (`boss_bg.py state` gaf `gone`). De oorzaak is vastgesteld door de code te
  lezen, niet door een draaiende worker te observeren. De fixture-test van ticket 35 legt het gedrag
  vast vóór de wijziging (rood) en erna (groen).
- **Kolom via `team`.** Of een achtergrond-worker nu al in de juiste kolom landt doordat de boss hem
  een bericht stuurde, hangt af van de track; met stap 1 maakt dat niet meer uit.

## Uitkomst (2026-12-04)

Gekozen na het prototype (branch `prototype/live-tickets` in org/agentview): variant A + C, met links. Gebouwd en live in org/agentview#67 (merge `40b6d02`).

- **Now** op de trackkaart: elke worker zonder pane (achtergrond-subagents van de boss, `claude --bg`-sessies uit `pm/<track>.bg-workers`) met teken, ticket, titel, soort, starttijd en links.
- **Tickets · N**: het ticketbord in lanes (working, in review, ready, blocked, done), met links naar het ticketbestand op GitHub, de sheaf-pagina en de PR's.
- Afwijking van dit voorstel: het ticket komt uit het label van de worker, niet uit `Claimed by`. Claimed by en Status lopen in echte tracks achter (gemeten op transcription-module).
