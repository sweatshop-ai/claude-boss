# Handoff: Otilia, headless-workers ticket 11 (2026-12-01)

**State:** both halves merged. claude-boss PR 193 as `06bcc68` (0.37.0, CI green on `db0e386`); agentview PR 59 into `dev` as `26b139c` (head `ad0786a`). Branches and worktrees of both repos are deleted. Ticket 11: six boxes ticked with evidence (in the ticket); **the live round trip is the one box left**, Status stays in-progress.

## Left to do
1. Bring the running FleetView to `26b139c`: `git -C /home/tiroir/Projects/agentview pull --ff-only` then `systemctl --user restart agentview.service` (the checkout is on `dev`, clean apart from an untracked `.scratch/sheaf-in-open-webui/`, 4 commits behind). Page: http://127.0.0.1:8765/ .
2. Ask a test question with the repo's own `boss-ask` (the plugin cache on this machine is 0.32.3, which has no card): `/home/tiroir/Projects/boss-plugin/skills/boss/bin/boss-ask headless-workers q1 --asker <session name> --option 'Yes::test' --option 'No'` with the text on stdin; then `... headless-workers q1 --wait` in the background. The owner presses an option in the card in FleetView; the wait prints `ANSWER q1: Yes.`.
3. Confirm what `card_wait` in `boss-pulse.py` assumes: the Stop-hook payload `background_tasks[].command` carries the `boss-ask ... --wait` command. If it does not, the pulse presses a blocker whose card is being waited on.
4. Tick box 6 of ticket 11 with that output, Status done naming both PRs; then ticket 16 retires the concierge.

## Follow-up tickets (all in `.scratch/headless-workers/issues/`)
15 second card does not ring; 16 retire the concierge; 18 card edge cases from review; 20 ladder skips an answered card; 22, 23 agentview (FIFO lock, stalled read, `asked_at` of `10**309`, repaint of an answered card; empty `CLAUDE_CONFIG_DIR`).

## Lessons
- Take ticket numbers from the boss, never myself (I took 17 and 18 and Kian had to renumber).
- Never run a file I did not touch on the laptop (`test_boss_merge`, 462 s, one flaky failure; ticket 21 is Kian's).
- On t-compute python3-venv is missing: `python3 -m venv --without-pip` plus get-pip.
