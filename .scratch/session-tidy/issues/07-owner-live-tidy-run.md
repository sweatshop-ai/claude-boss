# 07: The owner's live /tidy run

**What to build:** The owner runs `/tidy` once in a plain tmux session (not a boss session), so that the open boxes of ticket 05 can be ticked: tmux close of a Claude session, including save-then-close. Two throwaway test sessions are set up for it: `tidy-test6` (finished, no repo) and `tidy-test7` (`~/scratch-tidy-save`, local git with its own uncommitted note).

**Blocked by:** None

**Status:** ready-for-human

**Party:** thierry

- [ ] `tidy-test6` is closed and its tmux session is gone.
- [ ] `tidy-test7` saves its own note, then is closed.
- [ ] `~/.claude/pm/tidy-log.md` holds one line with a resume id for each.
