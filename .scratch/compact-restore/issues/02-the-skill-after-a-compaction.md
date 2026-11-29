# 02: The skill after a compaction points at what it lost

**What to build:** after an autocompact, Claude Code re-attaches an invoked skill as its first 20,000
characters plus `[... skill content truncated for compaction; use Read on the skill path if you need the full
text]`. Measured 2026-11-29 on a boss transcript (15 compactions): the `invoked_skills` attachment for
`claude-boss:boss` is exactly 20,000 characters, starting with `Base directory for this skill: <path>` and then
the body without frontmatter. `skills/boss/SKILL.md` is 96 KB (1445 lines); the cut falls at line 344, inside
`### 1. Session age`. Everything from `### 2. Broadcasts` on (Objective, Tracker, the protocols P6 to P17 with
P12's escalation ladder, the routing, Phases A to E, the safety rules, the references) never comes back, and
the boss does not know which part it is missing.

Add a `## Contents` section right after the first section (the six startup steps), inside the part that survives: one line per `## ` and
`### ` heading below it, with the exact heading text and the trigger for reading it (the branch that needs it). Each line
is a context pointer after `writing-for-agents`: the leading word first, one trigger per branch. The section
opens with one sentence saying that after a compaction the text below the cut is reached with `Read` on the
skill path, by heading.

The compaction restore (`boss-compact.py`, ticket 01) gains one line pointing at `## Contents` of the skill,
inside its 6 KB bound.

Out of scope: rewriting or splitting `SKILL.md` into references (it changes how every boss behaves, a separate
ticket if wanted).

**Status:** done (0.32.2, PR #187)

- [x] `test_skill_text.py`, red first: every `## ` and `### ` heading below `## Contents` appears verbatim in
      `## Contents`, and `## Contents` ends within the first 20,000 characters of what Claude Code re-attaches
      (the `Base directory` line with a long plugin cache path, then the body without frontmatter)
- [x] `test_boss_compact.py`: the restore names the skill's `## Contents`, and every fixture stays under 6 KB
- [x] CHANGELOG entry and a patch release
