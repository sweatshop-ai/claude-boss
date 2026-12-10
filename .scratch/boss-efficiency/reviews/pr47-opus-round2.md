# PR 47, Opus fallback round 2 (run by Ruben) — head 8e71db1 plus a text-only fix

Fresh Opus agent, briefed with the diff only. Verdict: GO. Transcribed from its report; tests run by it: 14 green; real run printed one correct line.

Checked, no defect: numeric comparison; cache cannot wedge (corrupt JSON / bad `until` / missing key refetch; miss cached 600 s; atomic write); pid reuse via procStart (real files hold the same value); no vacuous test.

Findings:
1. CHANGELOG.md:6 and version_gap.py:12 told different stories about the incident. VERIFIED. FIXED (both now say "0.19.x two days after 0.19.3 and 0.20.0"; the install record has since been overwritten, so no more exact claim).
2. urlopen timeout=3 does not cover DNS (version_gap.py:117). VERIFIED. ACCEPTED, no change: at most once per 10 minutes, one boss start.
3. A cache dir not named like a version would read as older (running(), :66-71). VERIFIED as code behaviour; REJECTED: every directory under the cache is a version today and Claude Code names them so.
4. `want is None or ...` counts a pid whose file lacks procStart (:89). VERIFIED. REJECTED: nothing can be verified without procStart, and every real file carries it; counting a live pid errs toward telling the owner.
