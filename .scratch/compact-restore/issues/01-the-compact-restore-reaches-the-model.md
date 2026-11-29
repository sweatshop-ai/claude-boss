# 01: The compact restore reaches the model

**What to build:** `skills/boss/boss-compact.py` (SessionStart, source `compact`) hands the boss back its
objective and tracker after an autocompact. Today it pastes both files whole, about 24–26 KB, and Claude Code
does not deliver that: an `additionalContext` over its limit (10.1 KB was refused) is saved to
`<transcript-dir>/tool-results/hook-…-additionalContext.txt` and the model gets a 2 KB preview. Measured
2026-11-29 on three boss transcripts (42 compactions): all 42 injections were
persisted, and the boss opened the saved file in none. Every goal file starts with `## Ticket graph` (a mermaid
block of 4.2–7.3 KB), so the 2 KB the boss sees are the restore head and the top of the graph; `## Outcome` and
the whole tracker never arrive.

Rebuild the injection after `writing-for-agents` (mattpocock-skills): the files on disk are the source of truth
and the injection is a cache of what the boss needs before its first tool call. Inline, in this order, what every
branch needs; put the rest behind a pointer that names the file and says when to read it.

| Inline (every branch) | From | Pointer only (some branches) |
|---|---|---|
| `## Outcome`, `## Done when`, `## Pause when` | `<track>.goal.md` | `## Ticket graph`, `## Next, in priority order`, `## Constraints`, `## Deliverables`, `## Tickets` |
| `## Roster`, `## Open blockers` | `<track>.md` | `## Decisions in force`, `## In flight…`, `## Pending / next up`, `## Provisional GO`, `## Premortem…`, the rest |

Sizes the inline set gives on today's files (restore head included): track A 3.2 KB,
track B 2.6 KB, track C 3.8 KB. `## Decisions in force` is 4.7 KB on track C alone, so it stays a
pointer.

The restore head, rewritten with the same skill:
- A checkable completion criterion: the restore is done when the boss has run `boss-lifecycle.sh list --mine`,
  read `## Open blockers` and read the pointed files its next action needs.
- Positive wording for the two prohibitions it carries today: work in flight stays with its worker; an open
  blocker's escalation ladder resumes from the T+0 recorded in the tracker.
- One pointer line per file, with the trigger: `<track>.md` before dispatching or answering about a ticket,
  `<track>.goal.md` before choosing the next ticket.

Sections are matched by `## ` heading prefix (headings vary: `## Premortem 2026-11-25 (…)`,
`## In flight (notes, not blockers)`). A missing inline section is named as missing in the injection, never
silently dropped. A file that cannot be read keeps today's message. Reading stays in `boss_store`
(`read_objective`, `read_tracker`); no `pm/` path is built in the hook (track-store ticket 02).

**Size bound:** the whole `additionalContext` stays under 6 KB. When the inline set is over it (a huge roster or
blocker list), cut it at a line boundary and end with `[cut at 6 KB: read <path>]`. 6 KB leaves margin under the
refused 10.1 KB; the exact Claude Code threshold was not measured.

Out of scope, separate tickets if wanted: SKILL.md is 95 KB and Claude Code re-attaches only its first 20,000
characters after a compaction (cut at line 344 of 1443, everything from `### 2. Broadcasts` on is lost); the three
trackers above are over their 15 KB cap (`boss-tracker archive`).

**Status:** ready-for-agent

- [x] `skills/boss/test_boss_compact.py`, red first: the injection for each fixture is under 6 KB, carries Outcome,
      Done when, Pause when, Roster and Open blockers verbatim and in that order, and names both files with their
      trigger; Ticket graph and Provisional GO are absent
- [x] Fixtures copied from the shapes of the three real goal and tracker files (sections and sizes, no client
      names or content: the repo is public; run the history check before pushing)
- [x] A missing section, an unreadable file and an over-bound inline set each have a test
- [x] `test_config_dir.py` still passes; the non-boss and non-compact paths stay silent
- [ ] Live check: after the next autocompact of a running boss, the transcript's `hook_additional_context` for
      `boss-compact` is inline (no `<persisted-output>`), and its size is recorded here
- [x] CHANGELOG entry and a patch release

Implemented in PR #185, released as 0.32.1 (merged 2026-11-29). Measured on the live files at merge time:
3.6, 4.0 and 4.8 KB for the three shapes; a tracker with 22 KB of open blockers is cut at 5.7 KB. These
include the restore head with absolute paths, which is why they sit above the 2.6–3.8 KB estimated above.
Open: the live check after the next real autocompact.
