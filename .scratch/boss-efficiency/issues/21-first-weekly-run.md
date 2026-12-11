# 21: The weekly routine runs on this machine

**What to build:** nothing; a check. The timer exists on this machine only after the owner updates the plugin and runs `install.sh`. Then confirm the timer is enabled, read its first run, and confirm a quiet week stays silent. Do it after ticket 12's rewrite, which changes the commit the plugin installs from.

**Blocked by:** None

**Status:** done

- [x] `systemctl --user list-timers` shows the timer enabled (the owner ran install.sh on 2026-11-05 at 19:24: boss-efficiency.timer enabled, next run Mon 2026-11-09 06:17)
- [x] The first run's report exists and its coverage line is there; the run was silent or said why not

2026-12-11 (Boris): `routines/reports/boss-efficiency-2026-11-09.md` exists with its coverage line; the log shows `0 window(s) with something to say`, exit 0. Later weekly reports up to 7 December exist.
