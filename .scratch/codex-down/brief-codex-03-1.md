You are reviewing a written TICKET (a spec), not a diff. Read only: change nothing, run nothing that writes.

The ticket: /home/tiroir/Projects/boss-plugin/.scratch/codex-down/issues/03-labelled-fallback-review.md
Its neighbours: issues/02-pr-review-command.md, issues/07-review-brief-and-comment.md, issues/08-fallback-review.md (same directory), and the rows citing 03 in /home/tiroir/Projects/boss-plugin/.scratch/codex-down/coverage.md.
The code it will change, in the worktree /home/tiroir/Projects/boss-plugin-wt/03-fallback-confined (git branch feat/03-fallback-confined):
  skills/boss/reviewer_chain.py   (Fallback, _claude, _run, run_chain, main/CLI)
  skills/boss/boss_review.py      (the PR review command; _ask_codex starts the chain in a child process with cwd=checkout)
  skills/boss/policy.py           (REVIEW_* constants)
  skills/boss/hermetic.py         (the Sandbox: stubs for codex/claude/gh that log argv, stdin, cwd)
  skills/boss/test_reviewer_chain.py, skills/boss/test_boss_review.py (the existing tests, their idiom)

Ticket 03 builds the confinement of the fallback reviewer (`claude` in read-only mode) and nothing else: `Fallback.extra_args`, `boss_review.fallback_spec()`, `boss_review.py --check-fallback`, policy constants, the timeout bound. Ticket 08 later runs it from `review()`.

Facts already established on this machine (claude 2.1.289), do not re-derive them:
  - `--tools` and `--mcp-config` are variadic (`--tools <tools...>`): `claude -p --tools Read ok` swallows `ok` as a second tool name and fails with "Input must be provided either through stdin or as a prompt argument"; `claude -p --tools Read -- ok` and `claude -p --tools Read --strict-mcp-config ok` both reach the model call. `--permission-mode <mode>` takes exactly one value.
  - `claude -p --output-format stream-json ok` fails with "When using --print, --output-format=stream-json requires --verbose".
  - The decisions in the ticket (the Opus fallback, the flag list, `extra_args` on Fallback, `when=("absent","timeout","error")`) are the owner's: do not argue them. Everything else is open.

Find what is wrong with the ticket as written, against the code as it is. Look hard at:
  1. Whether each box can be built and tested exactly as worded, with the code as it is. Name any box that contradicts the code, another box, or ticket 02/07/08.
  2. The working directory: the ticket says the call is "run with its working directory set to --checkout". Which function sets it? `_claude` and `_run` take no cwd; `_ask_codex` in boss_review.py gets the cwd by starting the chain as a child process. What does `--check-fallback` use as its working directory, and what is `--checkout` there? Is there a gap between what 03 builds and what 08 needs?
  3. The argv order and the variadic flags: where exactly do `extra_args` go relative to `-p`, `--model`, `--allowedTools` and the prompt, so that no variadic flag can swallow the prompt whatever `extra_args` holds? Is the exact-argv test in the ticket enough to catch a swallowed prompt?
  4. `--check-fallback`: what exactly does it run (the same argv as the real fallback plus stream-json and --verbose, built by the same function so the two cannot drift?), what does it read, and the pass rule over the init event (tools exactly Glob, Grep, Read; no MCP servers; model equal to the policy constant). What if there is no init event, two of them, a missing `mcp_servers` key, a `tools` that is not a list of strings, a model reported with a suffix? Exit codes (the command already uses 2, 3, 4, 6, 7; the ticket says 0 or 1): does 1 clash with anything? Which arguments does it need (`--repo`, `--pr`, `--author` are required today)?
  5. The elapsed-time test: is its bound sound given TERM_GRACE (2 s), process start-up and the stubs in hermetic.py? What slack is honest?
  6. The hermetic harness: does the ticket's test list leave a path where the real `claude`, `codex` or `gh` could be reached, or a real call made? Does `--check-fallback` as a subprocess keep the sandbox environment?
  7. Anything the ticket claims "checked 2026-10-04" that the code or the CLI help contradicts (the help text of the installed `claude --help` is readable; do not make model calls).
  8. What is missing that 08 will need from 03 (for example, how a `Fallback` with `extra_args` reaches the chain when `_ask_codex` starts the chain through its command line, which has no flag for it).

Do not review style. Do not suggest features beyond the ticket's scope unless 08 cannot be built without them.

Answer format: one numbered finding per problem: `N. [severity: blocker|major|minor] <the box or line of the ticket> - <what is wrong> - <the concrete failure: what a builder following the ticket would build or what would go unproved> - <a fix to the ticket text>`. Cite file:line for every claim about the code (a citation table at the end: finding number, file:line). Then, as the last line, exactly one of `VERDICT: GO` (the ticket is buildable as it stands) or `VERDICT: NO-GO` (a blocker or major must be fixed in the text first).
