# 01: Boss replies to the owner stay short

**Status:** done (PR 174, merged as 66ac02a, 0.30.1; Opus fallback GO, Codex recheck owed after 2026-11-20 14:10)
**Claimed by:** Ottilie
**Blocked by:**

## Wat Thierry zei (2026-11-20, tegen boss Jonas, track cross-track)

"Je moet niet telkens alles uitleggen hè, dat is niet efficiënt." Daarna: "Leg het uit aan Birgit zodat ze de volgende boss versie hiermee aanpast."

## Het probleem, gemeten in die sessie

Boss Jonas schreef na elke workermelding een samenvatting van 6 tot 15 regels aan Thierry: elke merge met sha, wat elke worker deed, wat nog wachtte, en "Voor jou staat er niets open". Er was geen blokkade, geen beslissing voor Thierry en geen vraag van hem. Alles stond al op de FleetView-kaart (team-line), op de doelpagina en in de ticketgraaf. Voorbeeld: Thierry vroeg niets; Rocco meldde zes merges; Jonas schreef twee alinea's plus een lijst.

## Gewenst gedrag (de regel voor SKILL.md)

- **Een boss zegt iets tegen de owner alleen bij:** een blokkade (via de concierge of AskUserQuestion, zoals nu), een beslissing van de owner, of een antwoord op een vraag die de owner stelde.
- **Routinevoortgang** (merges, workers die wachten of klaar zijn, tickets bijgewerkt, park) gaat naar de tracker, de doelpagina en team-line, niet in de chat. Hooguit één regel.
- **Een antwoord op een vraag** beantwoordt die vraag, zonder de stand van de hele track erbij.
- Geen afsluiter "Voor jou staat er niets open": team-line `--n 0` zegt dat al.

## Wat er te doen is

1. De regel in `skills/boss/SKILL.md` zetten op de plek waar de boss nu rapporteert aan de owner (Phase A / rapportage), kort, met dit incident in `references/incidents.md`.
2. Nagaan of de pulse-tekst (Stop hook "boss pulse") of de compaction-hook de boss aanzet tot een samenvatting in de chat; zo ja, aanpassen.
3. Release als volgende patchversie volgens de gewone gang (review één ronde, Codex na 2026-11-20 14:10 of accept-fallback).

## Tweede, kleiner punt uit dezelfde sessie (los ticket als je wilt)

Een merge die alleen `.md`, `docs/**` of `.scratch/**` wijzigt start in tt-tiroir geen main-run (`paths-ignore` in `.github/workflows/tests.yml`). Jonas liet een merger en een stage-worker ongeveer 20 minuten wachten op "main groen" op zo'n commit (0ce99243, `total_count` 0). Regel voor de boss: "main green" betekent de laatste run op een commit die code raakte; docs-only PR's mogen na elkaar gemerged worden zonder run ertussen. Mogelijk hoort dit in `boss_merge.py` (dry-run kan zeggen "docs-only, geen main-run te verwachten").
