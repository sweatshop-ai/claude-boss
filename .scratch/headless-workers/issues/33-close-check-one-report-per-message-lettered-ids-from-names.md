# 33: close check: one report per message, lettered ids, made-up from-names

**Status:** open (far-fetched)

**Blocked by:** 31

## What it does

Three far-fetched leftovers from the Codex round on PR 213 (ticket 31), in `skills/boss/close_check.py`.

## Done when

- [ ] A message that names two tickets is read one claim at a time: `Ticket 27 is in progress (pushed abc1234). Ticket 28 done, pushed def5678.` checks ticket 28 with def5678, not ticket 27 (test).
- [ ] A lettered ticket id such as `05a` is read from the report and matched to its file `05a-*.md`, using the frontier's id rules, not only numeric ids (test).
- [ ] The CLOSE line names the sender by its address (`from`), resolved the way SKILL.md says for a sender, not by `from-name`, which can be a title Claude Code made up for a background worker (test).
