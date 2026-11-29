# 03: A tracker over its cap is brought back by one command

**What to build:** `boss-tracker archive` appends stdin to `<track>.archive.md` and removes nothing from the live
file, so moving history out means a hand edit of the live tracker, and that edit is never made. Measured
2026-11-29: 6 of the 52 trackers written in the last 7 days are over the 15 KB cap (22 to 115 KB). The weight
sits in whole sections: a `## Resolved blockers` of 52 KB, an `## In flight (notes, not blockers)` of 18 KB, a
`## Log` of 115 KB on an older track, and `## Provisional GO` sections of 21 to 38 KB. Every full read of the
tracker (the first read of a boss, `boss-tracker show`, the pointer in the compaction restore) pays for that history.

- `boss-tracker archive <track> --section "<title>"` moves the body of the section whose heading matches `title`
  (on its prefix at a word boundary, as `tracker.excerpt` does) from the live file to the archive, under the
  tracker lock (`tracker.update`), with a `<!-- archived <time> from ## <heading> -->` line. The heading stays in
  the live file, empty, so writers that add lines to it keep working. Stdin `archive` works as before.
- Sections read by the tooling are refused with the name of the tool that reads them: `Roster`, `Open blockers`
  (the ladder), `Provisional GO` (`boss_recheck.py`), `Decisions in force`, `Pending / next up`.
- `boss-tracker check` and the over-cap note of `show` list the three largest sections with their sizes and
  print the `archive --section` command for each one that can be moved.
- `SKILL.md`, `## Tracker`: the over-cap step names `archive --section`, and the Contents line keeps its trigger.

Out of scope: shrinking `## Provisional GO` (its entries leave through `boss_recheck.py`); moving single cleared
lines out of `## Open blockers`.

**Status:** done (0.32.3)

- [x] Tests first (`test_tracker.py` or a new `test_boss_tracker_archive.py`): a section moves whole and its
      heading stays; prefix-only headings are not matched; a heading inside a sheaf comment is not a heading;
      a refused section leaves both files unchanged and exits non-zero; a concurrent writer under the lock is
      not lost; `check` names the three largest sections and the commands
- [x] Measured on copies of today's over-cap trackers: size before and after
- [x] CHANGELOG entry and a patch release

Measured 2026-11-29 on copies of the six over-cap trackers, moving every movable section from the largest
down until under the cap: 23.4 → 10.0 KB and 30.7 → 12.5 KB (under); 115.0 → 62.9 KB, 33.2 → 31.9, 27.7 → 26.6,
22.5 → 21.9 KB (still over). What stays is Provisional GO (21 to 38 KB on five of them) and, on one, an Open
blockers of 22.6 KB with 66 lines: both out of scope here, and the next ticket if the cap is to hold.
