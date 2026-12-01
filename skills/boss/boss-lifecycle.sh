#!/usr/bin/env bash
# boss-lifecycle.sh — tmux process lifecycle for /boss workers.
#
# tmux is used here for ONE thing only: talking to a SHELL PROMPT
# (spawn / retire / restart / move a worker session). That has always been
# reliable. All conversational coordination — dispatch, questions, status,
# reports — goes through SendMessage/ListAgents, never through this script.
#
# Usage:
#   boss-lifecycle.sh spawn <project-dir> [name-hint] [--model <name>] [--autocompact <size>] [--concierge]
#   boss-lifecycle.sh spawn --bg <project-dir> [name-hint] [--brief <file>] [--model <name>] [--autocompact <size>]
#   boss-lifecycle.sh retire|restart bg:<jobId> [...]   (restart takes --brief <file>)
#   boss-lifecycle.sh attach <bg:jobId|name>   open a tmux window running `claude attach <jobId>`
#   boss-lifecycle.sh who <from>               which ledger worker a message came from (its socket, sid or bg:<jobId>)
#   boss-lifecycle.sh claim <pane-id> [name] [--concierge]
#   boss-lifecycle.sh retire <pane-id> [--kill] [--require-idle [--expect-session S] [--expect-last U] [--wait-idle SECONDS [--stop-shells]]
#   boss-lifecycle.sh restart <pane-id> [--require-idle [--expect-session S] [--expect-last U] [--wait-idle SECONDS] [--stop-shells]]
#   boss-lifecycle.sh move <pane-id> <new-project-dir>
#   boss-lifecycle.sh list [--mine]
#
# BACKGROUND WORKERS (`spawn --bg`) are `claude --bg` sessions: no pane, no tmux
# stamp. Each is a line of the boss's track ledger pm/<track>.bg-workers, which
# also says who owns it, and is addressed as bg:<jobId>. claude stop and claude rm
# end it; `claude attach <jobId>` opens it.
#
# OWNERSHIP — several bosses run in parallel on this machine.
# tmux is global: `list-panes -a` sees every pane in every session, and a %N
# target resolves across sessions, so without a marker one boss can retire,
# restart or kill another boss's workers (or the other boss) by pane id alone.
# So every pane this script touches is stamped with `@boss_pane` = the pane id
# of the boss that owns it, the boss stamps its own pane on every invocation,
# and destructive commands refuse a pane owned by somebody else. Pass --force
# (anywhere in the arguments) for a deliberate takeover.
# A pane with NO `@boss_pane` is unowned, not protected: pre-existing sessions
# stay operable, and `claim` is how a boss takes responsibility for one.

set -euo pipefail

CLAUDE_CMD="${BOSS_CLAUDE_CMD:-claude}"
WORKER_MODEL_DEFAULT="${BOSS_WORKER_MODEL:-opus}"    # see launch_claude
# medium for every worker, Opus and Sonnet alike (the owner, 2026-10-20; was
# xhigh since 2026-09-08). Pinned here so a worker does not depend on the
# global effortLevel. The boss keeps its own effort in boss-start.
WORKER_EFFORT_DEFAULT="${BOSS_WORKER_EFFORT:-medium}"
BOSS_PANE="${TMUX_PANE:-}"
SHELL_CMDS='^(bash|zsh|fish|sh|dash)$'

# --force and --model <name> may appear anywhere; strip them before the
# subcommand sees the args. MODEL selects the model the worker runs on:
# see "Choosing a worker's model" in SKILL.md — the criterion is NOT task size.
# --autocompact <size> (100k..1M, as claude takes it) moves that worker's
# compaction off the owner's global autoCompactWindow: a later one for a ticket
# that has to hold many files at once. See "1. Context" in SKILL.md.
# --require-idle, --expect-session <id> and --expect-last <uuid> are the
# require-idle restart path (see retire_require_idle); --force does not relax them.
# --wait-idle <seconds> turns the busy refusal into a timer: see retire_require_idle.
# --stop-shells lets a restart go through on a worker whose turn is over and that
# still has background work running; --force does not imply it.
FORCE=""
MODEL=""
AUTOCOMPACT=""
ROLE=""
REQUIRE_IDLE=""
STOP_SHELLS=""
EXPECT_SESSION=""
EXPECT_LAST=""
WAIT_IDLE=""
BG=""
BRIEF=""
BRIEF_TEXT=""
_args=()
_want=""
for _a in "$@"; do
  if [[ -n "$_want" ]]; then printf -v "$_want" '%s' "$_a"; _want=""
  elif [[ "$_a" == "--force" ]]; then FORCE=1
  elif [[ "$_a" == "--require-idle" ]]; then REQUIRE_IDLE=1
  elif [[ "$_a" == "--stop-shells" ]]; then STOP_SHELLS=1
  elif [[ "$_a" == "--concierge" ]]; then ROLE=concierge
  elif [[ "$_a" == "--bg" ]]; then BG=1
  elif [[ "$_a" == "--brief" ]]; then _want=BRIEF
  elif [[ "$_a" == "--model" ]]; then _want=MODEL
  elif [[ "$_a" == --model=* ]]; then MODEL="${_a#--model=}"
  elif [[ "$_a" == "--autocompact" ]]; then _want=AUTOCOMPACT
  elif [[ "$_a" == --autocompact=* ]]; then AUTOCOMPACT="${_a#--autocompact=}"
  elif [[ "$_a" == "--expect-session" ]]; then _want=EXPECT_SESSION
  elif [[ "$_a" == "--expect-last" ]]; then _want=EXPECT_LAST
  elif [[ "$_a" == "--wait-idle" ]]; then _want=WAIT_IDLE
  else _args+=("$_a"); fi
done
if [[ -n "$_want" ]]; then printf '%s\n' "an option needs a value" >&2; exit 1; fi
if [[ -z "$REQUIRE_IDLE" && ( -n "$EXPECT_SESSION" || -n "$EXPECT_LAST" || -n "$WAIT_IDLE" || -n "$STOP_SHELLS" ) ]]; then
  printf '%s\n' "--expect-session / --expect-last / --wait-idle / --stop-shells only apply with --require-idle" >&2; exit 1
fi
# Checked here against claude's own rule (auto, or 100k..1M; a bare number
# under 1000 means thousands): a value claude refuses made it exit in the new
# pane, and spawn waited 30 s and left that pane behind.
if [[ "${AUTOCOMPACT,,}" == auto ]]; then AUTOCOMPACT=auto; fi
if [[ -n "$AUTOCOMPACT" && "${AUTOCOMPACT,,}" != auto ]]; then
  _ac_ok=""
  if [[ "${AUTOCOMPACT,,}" =~ ^([0-9]{1,7})([km]?)$ ]]; then
    _n=$((10#${BASH_REMATCH[1]}))
    case "${BASH_REMATCH[2]}" in
      k) _n=$((_n * 1000)) ;;
      m) _n=$((_n * 1000000)) ;;
      *) if (( _n < 1000 )); then _n=$((_n * 1000)); fi ;;
    esac
    if (( _n >= 100000 && _n <= 1000000 )); then _ac_ok=1; fi
    # Sent and stamped in one plain form (0100K -> 100k), which claude takes.
    AUTOCOMPACT="$((10#${BASH_REMATCH[1]}))${BASH_REMATCH[2]}"
  fi
  if [[ -z "$_ac_ok" ]]; then
    printf '%s\n' "--autocompact takes auto or a size from 100k to 1M, got \"$AUTOCOMPACT\"" >&2; exit 1
  fi
fi
if [[ -n "$WAIT_IDLE" && ! "$WAIT_IDLE" =~ ^[0-9]+$ ]]; then
  printf '%s\n' "--wait-idle takes a number of seconds" >&2; exit 1
fi
# "08" is a decimal number of seconds, not an octal one the arithmetic rejects.
if [[ -n "$WAIT_IDLE" ]]; then WAIT_IDLE=$((10#$WAIT_IDLE)); fi
# How often a waiting restart reads the status. A word sleep cannot read stops
# the script with no ERROR line, and below one second the wait is a tight loop
# of python status reads, so it is floored at 1 s.
RETRY_EVERY="${BOSS_RETRY_EVERY:-20}"
if [[ -n "$WAIT_IDLE" ]]; then
  if [[ ! "$RETRY_EVERY" =~ ^[0-9]+(\.[0-9]+)?$ ]]; then
    printf 'ERROR: BOSS_RETRY_EVERY takes a number of seconds, got "%s"\n' "$RETRY_EVERY" >&2; exit 1
  fi
  RETRY_EVERY=$(awk -v e="$RETRY_EVERY" 'BEGIN { print (e < 1) ? 1 : e }')
fi
set -- ${_args[@]+"${_args[@]}"}
if [[ -n "$AUTOCOMPACT" && "${1:-}" != spawn ]]; then
  printf '%s\n' "--autocompact only applies to spawn: restart and move keep the window stamped on the pane" >&2; exit 1
fi
if [[ -n "$ROLE" && "${1:-}" != spawn && "${1:-}" != claim ]]; then
  printf '%s\n' "--concierge only applies to spawn and claim: a worker must not get AskUserQuestion" >&2; exit 1
fi
if [[ -n "$BG" && ( "${1:-}" != spawn || -n "$ROLE" ) ]]; then
  printf '%s\n' "--bg only applies to spawning a worker: the concierge keeps a pane, and a background worker is addressed as bg:<jobId>" >&2; exit 1
fi
if [[ -n "$BRIEF" ]]; then
  if [[ ! ( -n "$BG" || ( "${1:-}" == restart && "${2:-}" == bg:* ) ) ]]; then
    printf '%s\n' "--brief only applies to spawn --bg and restart bg:<jobId>" >&2; exit 1
  fi
  if [[ ! -f "$BRIEF" || ! -r "$BRIEF" ]]; then printf 'cannot read the brief %s\n' "$BRIEF" >&2; exit 1; fi
  BRIEF=$(cd "$(dirname "$BRIEF")" && pwd)/$(basename "$BRIEF")
  # Read once, here: a file that grows during `restart --wait-idle` cannot outgrow the check below.
  # It travels as one argument, which Linux caps at 128 KiB. Refused here, before a
  # restart removes the old worker.
  BRIEF_TEXT=$(cat "$BRIEF") || { printf 'cannot read the brief %s\n' "$BRIEF" >&2; exit 1; }
  if (( $(printf '%s' "$BRIEF_TEXT" | wc -c) > 100000 )); then
    printf 'the brief %s is too long for a prompt (over 100000 bytes): name the file in a short brief\n' "$BRIEF" >&2; exit 1
  fi
fi

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

pane_prop() { tmux display-message -p -t "$1" "$2"; }

PANES_PY="$(dirname "${BASH_SOURCE[0]}")/boss-panes.py"
BG_PY="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/boss_bg.py"

# Which session runs in a pane and which boss owns it are fleet.py's rules;
# boss-panes.py is its command line. Fields are asked for by name, "-" if empty.
pane_field() { python3 "$PANES_PY" get "$1" "$2" 2>/dev/null || true; }
# The owner fails closed: an empty answer would read as "unowned", which the
# cross-boss guard in resolve_pane lets through.
pane_owner() {
  local o
  o=$(python3 "$PANES_PY" get "$1" owner 2>/dev/null) && [[ -n "$o" ]] ||
    die "cannot read the owner of $1 (boss-panes.py get failed); not touching it"
  [[ "$o" == "-" ]] || printf '%s' "$o"
}

# A worker has ONE name: the one the claude-agent-names plugin gave it, which is
# also what ListAgents shows and SendMessage resolves. This script used to keep a
# second name in @worker_name and the skill carried a page of prose about
# reconciling the two when they disagreed. They cannot disagree now: @worker_name
# is a mirror the watchdog reads, and the plugin is the store.
agent_name() { local n; n=$(pane_field "$1" name); [[ "$n" == "-" ]] || printf '%s' "$n"; }
agent_status() { pane_field "$1" status; }
set_agent_name() { python3 "$PANES_PY" --set-name "$1" "$2" 2>/dev/null || true; }

# After a restart or move: wait for the new session's name, mirror it onto the
# pane and leave it in SETTLED_NAME. A name another live session holds is not
# handed out twice, so the worker can come back under another one; say so
# rather than report the old name the owner would then address in vain.
# Call it as a plain command, never in $(...), where set -e is off: a failed
# tmux set-option must stop the script, since the watchdog only sees panes
# that carry @worker_name.
settle_name() {
  local pane=$1 keep=$2 n=""
  for _ in 1 2 3 4 5 6; do
    n=$(agent_name "$pane"); [[ -n "$n" ]] && break; sleep 2
  done
  mirror_name "$pane" >/dev/null
  n=$(agent_name "$pane")
  if [[ -n "$keep" && "$n" != "$keep" ]]; then
    printf 'WARN: %s came back as %s, not %s: another live session holds %s\n' \
      "$pane" "${n:-unnamed}" "$keep" "$keep" >&2
  fi
  SETTLED_NAME=${n:-unnamed}
}

# Name a session before it exists: choose its id, give the name to that id
# through cc-agent-names, and print the id for launch_claude. The plugin's hook
# then names the session at SessionStart and tells it so. Setting the name
# after the start is too late: the hook has already told the session another
# name, and it signs its messages with that one (cc-agent-names#5). Prints
# nothing without agent-name; the caller then sets the name after the start.
preassign_name() {
  local name=$1 sid
  [[ -n "$name" && "$name" != "-" ]] && command -v agent-name >/dev/null || return 0
  sid=$(python3 -c 'import uuid; print(uuid.uuid4())') || return 0
  agent-name set "$sid" "$name" >/dev/null 2>&1 || return 0
  printf '%s' "$sid"
}

# Mirror the plugin's name onto the pane. The boss-workers-watch routine only
# reports a crashed worker for panes carrying @worker_name, so an unmirrored
# pane is invisible to the watchdog.
mirror_name() {
  local pane=$1 n
  n=$(agent_name "$pane")
  [[ -n "$n" && "$n" != "-" ]] || return 0
  # The title is for reading, so a concierge's carries its role. @worker_name is
  # an address that the watchdog and fleet.py match on: it stays the bare name.
  local shown=$n
  [[ "$(pane_prop "$pane" '#{@worker_role}' 2>/dev/null || true)" == concierge ]] && shown="$n [concierge]"
  tmux set-option -p -t "$pane" @worker_name "$n"
  tmux set-option -p -t "$pane" @custom_title "$shown — $(basename "$(pane_prop "$pane" '#{pane_current_path}')")"
  printf '%s' "$n"
}

# Refuse to stop a session mid-turn. retire sends Escape Escape /exit, which
# against a running turn aborts live work — the tool call it was waiting on is
# lost and nothing records that it happened. `busy` in the session's own peer
# file is the safe-point signal.
assert_not_busy() {
  local pane=$1 st
  st=$(agent_status "$pane")
  # Stopping a concierge on its dialog erases the question and those queued behind it.
  local wf; wf=$(pane_field "$pane" waiting_for)
  if [[ "$st" == "waiting" && ( "$wf" == "input needed" || "$wf" == "-" ) \
        && "$(pane_prop "$pane" '#{@worker_role}' 2>/dev/null || true)" == concierge ]]; then
    [[ -n "$FORCE" ]] && { printf 'WARN: --force: stopping %s with a question open\n' "$pane" >&2; return 0; }
    die "$pane is a concierge holding the owner's question. Wait for the answer."
  fi
  [[ "$st" == "busy" ]] || return 0
  [[ -n "$FORCE" ]] && { printf 'WARN: --force: stopping %s while it is BUSY; its in-flight turn is lost\n' "$pane" >&2; return 0; }
  die "$pane is BUSY — a turn is in flight and stopping it now aborts that work.
  Wait for it to go idle, or ask it to reach a stopping point first.
  Pass --force only if the owner has said to interrupt it."
}

# Mark this boss's own pane as owned-by-itself, so a PEER boss's resolve_pane
# refuses it too — otherwise the guard would protect workers but not bosses.
# Runs on every invocation, so a boss claims itself by doing anything at all;
# a pane whose session is not a boss (a worker that ran this script) is left
# alone: stamp-self checks for the session's boss file.
self_register() {
  [[ -n "$BOSS_PANE" ]] || return 0
  python3 "$PANES_PY" stamp-self "$BOSS_PANE" 2>/dev/null || true
}

claim_pane() {
  python3 "$PANES_PY" stamp "$1" "$BOSS_PANE"
}

# tmux exits 0 with empty output for a nonexistent %N target, which would
# silently fall through to the current pane — so require a real %<digits> back.
resolve_pane() {
  local target=$1 id owner
  [[ "$target" != bg:* ]] || die "$target is a background worker: it has no pane to claim or move"
  id=$(pane_prop "$target" '#{pane_id}' 2>/dev/null) || true
  [[ "$id" =~ ^%[0-9]+$ ]] || die "no such pane: $target"
  [[ -n "$BOSS_PANE" && "$id" == "$BOSS_PANE" ]] && die "refusing to operate on the boss's own pane ($id)"

  # Cross-boss guard. Empty owner = unowned, allowed (adoption still works).
  # resolve_pane runs inside $(...), where bash ignores set -e: exit by hand.
  owner=$(pane_owner "$id") || exit 1
  if [[ -n "$owner" && -n "$BOSS_PANE" && "$owner" != "$BOSS_PANE" ]]; then
    if [[ -z "$FORCE" ]]; then
      die "$id belongs to another boss (pane $owner), not you ($BOSS_PANE).
  Its own boss is managing it and expects it to stay put; retiring or killing it
  destroys that session's context silently. Ask the owner, or pass --force if they
  has told you to take it over."
    fi
    printf 'WARN: --force: operating on %s, owned by another boss (pane %s)\n' "$id" "$owner" >&2
  fi
  printf '%s' "$id"
}

# wait_for_cmd <pane> <regex> <seconds> — poll pane_current_command
wait_for_cmd() {
  local pane=$1 want=$2 secs=$3 i
  for ((i = 0; i < secs; i++)); do
    [[ $(pane_prop "$pane" '#{pane_current_command}') =~ $want ]] && return 0
    sleep 1
  done
  return 1
}

# last resort only: confirm a shell prompt is actually drawn
prompt_visible() {
  tmux capture-pane -t "$1" -p -S -3 | grep -qE '[❯\$#>] *$'
}

launch_claude() {
  local pane=$1 dir=$2 sid=${3:-}
  local cmd="$CLAUDE_CMD"
  # A worker's model is recorded on the pane so `list` shows it and a restart
  # keeps it: a worker silently downgraded on restart is worse than one that
  # was never downgraded.
  local m="${MODEL:-$(pane_prop "$pane" '#{@worker_model}' 2>/dev/null || true)}"
  # No model asked for and none stamped: a worker runs on Opus, whatever the
  # global `model` setting says. /model writes that setting for every new
  # session, so a boss moved to Fable would otherwise drag every worker along
  # at twice the output price (2026-09-08). Override per spawn with --model,
  # or for the machine with BOSS_WORKER_MODEL.
  # The role is on the pane for the same reason. A concierge reads a question
  # and passes it on, so it needs no Opus.
  local r="${ROLE:-$(pane_prop "$pane" '#{@worker_role}' 2>/dev/null || true)}"
  if [[ "$r" == concierge ]]; then m="${m:-sonnet}"; fi
  m="${m:-$WORKER_MODEL_DEFAULT}"
  cmd="$cmd --model ${m@Q} --effort ${WORKER_EFFORT_DEFAULT@Q}"
  # A compaction window given at spawn is on the pane too, so a restart keeps it.
  local ac="${AUTOCOMPACT:-$(pane_prop "$pane" '#{@worker_autocompact}' 2>/dev/null || true)}"
  if [[ -n "$ac" ]]; then cmd="$cmd --autocompact ${ac@Q}"; fi
  # Only the boss asks the owner. A worker's AskUserQuestion rings the chime
  # for a pane nobody watches and stalls its ticket; without the tool, a
  # blocker goes to the boss by SendMessage (Thierry, 2026-10-30). The concierge
  # is the exception: holding that question is its whole job.
  if [[ "$r" == concierge ]]; then
    local brief="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/references/concierge-brief.md"
    cmd="$cmd --append-system-prompt-file ${brief@Q}"
  else
    cmd="$cmd --disallowedTools AskUserQuestion"
  fi
  if [[ -n "$sid" ]]; then cmd="$cmd --session-id ${sid@Q}"; fi
  tmux send-keys -t "$pane" "cd ${dir@Q}" Enter
  sleep 1
  tmux send-keys -t "$pane" "$cmd" Enter
  wait_for_cmd "$pane" '^(claude|node)$' 30 ||
    die "claude did not start in $pane (current: $(pane_prop "$pane" '#{pane_current_command}'))"
}

# The memory floor: no worker limit, but never below policy.MEMORY_FLOOR_GB free. A
# concierge is exempt: it holds the owner's questions and is the cheapest session there is.
# The check and the launch are one step across every boss on the machine: two bosses
# reading the same MemAvailable would both pass. The lock is held until the new worker has
# grown to the size check estimated for it (memfloor.py settle, at most 30 s), since a starting claude has
# taken little of it yet. One lock per user, whatever CLAUDE_CONFIG_DIR a boss runs under;
# a spawn queued behind another boss gives up after BOSS_SPAWN_LOCK_WAIT seconds (60), inside a tool timeout.
# Takes the lock into `memlock`, which the caller declares, and checks the floor under it.
take_spawn_lock() {
  local lockfile=${BOSS_SPAWN_LOCK:-} wait=${BOSS_SPAWN_LOCK_WAIT:-60}
  if [[ -z "$lockfile" ]]; then
    # No runtime dir: a private per-user directory, never a predictable name in a shared /tmp.
    local lockdir=${XDG_RUNTIME_DIR:-${TMPDIR:-/tmp}/claude-boss-$(id -u)}
    mkdir -p -m 0700 "$lockdir" 2>/dev/null || true
    [[ -d "$lockdir" && ! -L "$lockdir" && -O "$lockdir" && "$(stat -c %a "$lockdir")" == 700 ]] \
      || die "spawn refused (lock directory $lockdir is not private to this user)"
    lockfile=$lockdir/claude-boss-spawn-$(id -u).lock
  fi
  exec {memlock}>>"$lockfile" || die "spawn refused (cannot open the spawn lock $lockfile)"
  flock -w "$wait" "$memlock" \
    || die "spawn refused (another boss is spawning: waited $wait s for the spawn lock; try again shortly)"
  python3 "$(dirname "${BASH_SOURCE[0]}")/memfloor.py" check --boss "$BOSS_PANE" || die "spawn refused (memory floor)"
}

cmd_spawn() {
  local dir=${1:-} hint=${2:-} memlock=
  [[ -n "$dir" ]] || die "usage: spawn <project-dir> [name-hint]"
  [[ -d "$dir" ]] || die "not a directory: $dir"
  # Before the path is made absolute: $(...) would drop a trailing newline and name a sibling folder.
  if [[ -n "$BG" ]]; then bg_dir_ok "$dir"; fi
  dir=$(cd "$dir" && pwd)
  if [[ -n "$BG" ]]; then spawn_bg "$dir" "$hint"; return; fi

  if [[ -n "$ROLE" ]]; then
    local live; live=$(python3 "$PANES_PY" concierge --boss "$BOSS_PANE" 2>/dev/null || true)
    if [[ -n "$live" ]]; then printf '%s\n' "$live"; return 0; fi
  fi

  if [[ -z "$ROLE" ]]; then take_spawn_lock; fi

  local pane
  pane=$(tmux split-window -d -c "$dir" -P -F '#{pane_id}')
  tmux select-layout tiled >/dev/null 2>&1 || true
  sleep 1
  if [[ -n "$ROLE" ]]; then tmux set-option -p -t "$pane" @worker_role "$ROLE"; fi
  local sid; sid=$(preassign_name "$hint")
  launch_claude "$pane" "$dir" "$sid"
  if [[ -n "$memlock" ]]; then
    python3 "$(dirname "${BASH_SOURCE[0]}")/memfloor.py" settle --boss "$BOSS_PANE" \
      --pid "$(pane_prop "$pane" '#{pane_pid}' 2>/dev/null || true)" --timeout "${BOSS_SPAWN_SETTLE:-30}" || true
    exec {memlock}>&-
  fi

  claim_pane "$pane"
  if [[ -n "$MODEL" ]]; then tmux set-option -p -t "$pane" @worker_model "$MODEL"; fi
  if [[ -n "$AUTOCOMPACT" ]]; then tmux set-option -p -t "$pane" @worker_autocompact "$AUTOCOMPACT"; fi

  # The plugin names the session at SessionStart; give it a moment, then either
  # adopt that name or, if a hint was given, set it THROUGH the plugin so both
  # sides keep one value. Never invent a name that lives only on the pane.
  local n=""
  for _ in 1 2 3 4 5 6; do
    n=$(agent_name "$pane"); [[ -n "$n" && "$n" != "-" ]] && break; sleep 2
  done
  if [[ -n "$hint" && -z "$sid" ]]; then set_agent_name "$pane" "$hint" >/dev/null; fi
  n=$(mirror_name "$pane")
  printf '%s\t%s\n' "$pane" "${n:-unnamed}"
}

# Does a process in the pane's tree run with the concierge brief? The role is
# tmux state and a reboot erases it, so claim --concierge puts it back, but only
# on a session that really started as a concierge: launch_claude gives exactly
# that one `--append-system-prompt-file .../references/concierge-brief.md`, and a
# flag alone must never give a worker AskUserQuestion. The file name elsewhere in
# a pane (an editor, a grep, a tool call) is not the flag, so the argument vector
# is read from /proc and the path must follow the flag directly.
pane_runs_concierge_brief() {
  local pid p; pid=$(pane_prop "$1" '#{pane_pid}' 2>/dev/null || true)
  [[ "$pid" =~ ^[0-9]+$ ]] || return 1
  for p in $(ps -eo pid=,ppid= | awk -v root="$pid" '
      { par[$1] = $2 }
      END { for (q in par) for (x = q; x != "" && x != 0; x = par[x]) if (x == root) { print q; break } }'); do
    { tr '\0' '\n' <"/proc/$p/cmdline"; } 2>/dev/null | awk '
      prev == "--append-system-prompt-file" && $0 ~ /\/references\/concierge-brief\.md$/ { found = 1 }
      { prev = $0 }
      END { exit !found }' && return 0
  done
  return 1
}

cmd_claim() {
  local target=${1:-} name=${2:-}
  [[ -n "$target" ]] || die "usage: claim <pane-id> [name]"
  [[ -n "$BOSS_PANE" ]] || die "claim needs a boss pane (TMUX_PANE is unset)"
  local pane; pane=$(resolve_pane "$target")
  if [[ -n "$ROLE" ]]; then
    pane_runs_concierge_brief "$pane" ||
      die "$pane does not run with the concierge brief: not marking it a concierge (a worker must not get AskUserQuestion)"
  fi
  claim_pane "$pane"
  if [[ -n "$ROLE" ]]; then tmux set-option -p -t "$pane" @worker_role "$ROLE"; fi
  if [[ -n "$name" ]]; then set_agent_name "$pane" "$name" >/dev/null; fi
  local n; n=$(mirror_name "$pane")
  printf 'claimed %s as %s\n' "$pane" "${n:-unnamed}"
}

# The exit dialog of an IDLE session is about background work it left running:
# an orphaned curl, a watcher, a forgotten server. Nothing of the conversation
# is lost by stopping it, and leaving the dialog up blocks the restart until
# someone presses a key in the pane (2026-09-22 Sinead, 2026-10-21 Tobias).
# Confirm "Exit and stop tasks" only when the screen shows exactly that option
# selected, and print what is stopped. Returns 1, touching nothing, when the
# dialog is not that one; 2 when it was confirmed but the session has not
# reached the shell in time (SessionEnd hooks): it is exiting, leave it be.
stop_leftover_background() {
  local pane=$1 screen
  screen=$(tmux capture-pane -t "$pane" -p)
  grep -q 'Background work is running' <<<"$screen" || return 1
  grep -q '❯ 1\. Exit and stop tasks' <<<"$screen" || return 1
  printf 'background work %s left running will be stopped:\n' "$pane" >&2
  awk '/will stop when you exit/{f=1;next} /❯/{f=0} f&&NF{print "  " $0}' <<<"$screen" >&2
  tmux send-keys -t "$pane" Enter
  wait_for_cmd "$pane" "$SHELL_CMDS" "${BOSS_EXIT_WAIT:-15}" || return 2
}

# A status that still bars the restart. `busy` and `waiting` always do. `shell`
# (background work running) does too, unless --stop-shells was given and the
# transcript shows the turn over: a finished turn is not a finished task (a
# worker waiting on CI with a Monitor armed reads exactly so), so without the
# flag the wait keeps waiting and the restart refuses.
still_busy() {
  local st=$1 over=$2
  [[ "$st" =~ ^(busy|waiting)$ || "$st" == shell && ( -z "$STOP_SHELLS" || "$over" != 1 ) ]]
}

# What a refusal can say about background work without typing at the pane: the
# kinds and counts in the footer ("2 shells", "1 monitor"; measured on Claude
# Code 2.1.311). The commands are listed only by the exit dialog, which opens
# on /exit, so they are printed under --stop-shells and never here.
background_counts() {
  local screen; screen=$(tmux capture-pane -t "$1" -p 2>/dev/null | tail -5)
  { grep -oE '[0-9]+ (shell|monitor)s?' <<<"$screen" || true; } | sort -u | paste -sd, - | sed 's/,/, /g'
}

# The refusal for a worker the status calls busy: `shell` says whether the turn
# is over, so the boss can tell a finished task from one in flight.
refuse_busy() {
  local pane=$1 st=$2 over=$3 after=${4:-} counts
  if [[ "$st" == shell && "$over" == 1 ]]; then
    counts=$(background_counts "$pane")
    die "$pane: turn over, background work still running${counts:+ ($counts)}$after: not retiring (--require-idle); a Monitor waiting on CI looks exactly like this. Look at the pane or ask the worker; --stop-shells stops it and prints each job"
  elif [[ "$st" == shell ]]; then
    die "$pane: a turn is in flight with background work running$after: not retiring (--require-idle)"
  fi
  die "$pane is still $st$after: not retiring (--require-idle)"
}

# --require-idle: stop the session only if it is idle at the last possible
# moment, and never with Escape. Measured on Claude Code 2.1.276
# (2026-09-18): /exit does not queue behind a busy turn.
# With a tool running it opens a "Background work is running" dialog and the
# turn goes on; one Escape closes that dialog and nothing else. With the model
# generating and no tool yet, /exit exits at once and the turn is lost. Two
# Escapes abort ANY busy turn, so this path sends none before /exit. What is
# left is the gap between the read below and the keystroke.
retire_require_idle() {
  local pane=$1 row sid st pin past over owner0 owner1
  # resolve_pane checked the owner once, before any wait. Read it again before
  # every status read, so the last owner read comes BEFORE the last status read
  # and adds nothing to the gap between "idle" and the keystroke. Another boss
  # may claim the pane meanwhile; /exit would then stop a session that is not
  # ours (the same rule as resolve_pane: foreign and not --force, or changed).
  owner0=$(pane_owner "$pane") || exit 1
  owner1=$owner0
  row=$(python3 "$PANES_PY" --state "$pane" 2>/dev/null) || true
  IFS=$'\t' read -r sid st pin past over <<<"$row"
  # --wait-idle: a busy worker is read again on a timer instead of being
  # refused, and the boss is not left waiting on an idle notice that may never
  # come (a sampled gap: 92 minutes). Only the status read repeats; nothing is
  # typed until a read says idle, and the session and pin checks below still
  # run on that last read, so a busy worker is never typed at.
  if [[ -n "$WAIT_IDLE" ]] && still_busy "$st" "$over"; then
    local t0=$SECONDS first_pin=$pin
    printf '%s is %s: retrying every %s s for up to %s s, nothing is typed meanwhile\n' \
      "$pane" "$st" "$RETRY_EVERY" "$WAIT_IDLE" >&2
    while still_busy "$st" "$over" && (( SECONDS - t0 < WAIT_IDLE )); do
      # The last sleep is the time left, so a wait of N s ends at N s.
      sleep "$(awk -v e="$RETRY_EVERY" -v l=$((WAIT_IDLE - (SECONDS - t0))) 'BEGIN { print (l < 0) ? 0 : (l < e) ? l : e }')"
      owner1=$(pane_owner "$pane") || exit 1
      row=$(python3 "$PANES_PY" --state "$pane" 2>/dev/null) || true
      IFS=$'\t' read -r sid st pin past over <<<"$row"
    done
    still_busy "$st" "$over" && refuse_busy "$pane" "$st" "$over" " after $WAIT_IDLE s"
    # A turn that ran meanwhile wrote records, so a pin taken before the wait
    # cannot match. Say that, not "new input since the check".
    [[ -z "$EXPECT_LAST" || "$pin" == "$EXPECT_LAST" || "$pin" == "$first_pin" ]] ||
      die "$pane ran a turn during the wait (last record ${pin:--}, expected $EXPECT_LAST): --expect-last cannot hold across --wait-idle; not retiring"
  fi
  [[ -z "$EXPECT_SESSION" || "$sid" == "$EXPECT_SESSION" ]] ||
    die "$pane runs session ${sid:--}, not $EXPECT_SESSION: not retiring (--require-idle)"
  [[ "$EXPECT_LAST" != "-" && "$pin" != "-" || -z "$EXPECT_LAST" ]] ||
    die "$pane: no pin to compare (expected ${EXPECT_LAST}, found ${pin:--}): not retiring"
  [[ -z "$EXPECT_LAST" || "$pin" == "$EXPECT_LAST" ]] ||
    die "$pane has new input since the check (last record ${pin:--}, expected $EXPECT_LAST): not retiring"
  # `shell` passes only under --stop-shells and only when the transcript shows
  # the turn over; then /exit opens the dialog that lists the background work
  # and stop_leftover_background prints and confirms it.
  if [[ "$st" == "shell" ]]; then
    still_busy "$st" "$over" && refuse_busy "$pane" "$st" "$over"
  elif [[ "$st" != "idle" ]]; then
    die "$pane status is '${st:-unknown}', not idle: not retiring (--require-idle)"
  fi
  if [[ "$st" == "shell" ]]; then
    printf '%s: its turn is over and background work is still running; --stop-shells: the restart will stop it (the list follows)\n' \
      "$pane" >&2
  fi
  [[ "$owner1" == "$owner0" ]] ||
    die "$pane changed owner during the check (was ${owner0:-nobody}, now ${owner1:-nobody}): not retiring"
  [[ -z "$owner1" || -z "$BOSS_PANE" || "$owner1" == "$BOSS_PANE" || -n "$FORCE" ]] ||
    die "$pane belongs to another boss (pane $owner1), not you ($BOSS_PANE): not retiring"
  tmux send-keys -t "$pane" '/exit' Enter
  wait_for_cmd "$pane" "$SHELL_CMDS" "${BOSS_EXIT_WAIT:-15}" && return 0
  # The screen goes into a variable first: with `| grep -q` under pipefail, grep
  # leaving at its first match can make the writer fail on a loaded machine.
  local dialog_screen; dialog_screen=$(tmux capture-pane -t "$pane" -p)
  if grep -q 'Background work is running' <<<"$dialog_screen"; then
    # Same session on the same input as before /exit (the 4th field leaves out
    # the records /exit writes itself): no turn started, so the dialog lists
    # leftovers. Anything else is a turn in the gap. The status cannot be
    # asked to read idle here: with this dialog up the session reports
    # `waiting` (measured 2026-11-04, Claude Code 2.1.311), which refused every
    # idle worker that had background work left.
    local sid2 st2 pin2 past2 rc=1
    IFS=$'\t' read -r sid2 st2 pin2 past2 _ <<<"$(python3 "$PANES_PY" --state "$pane" 2>/dev/null)"
    # Both pins must be real: with no transcript --state prints `-` twice, and
    # "no change" between two blanks proves nothing. Doubt refuses, as at
    # --expect-last: the dialog is closed with one Escape below.
    if [[ -z "$past" || "$past" == "-" ]]; then
      tmux send-keys -t "$pane" Escape
      die "$pane: no transcript pin to compare after /exit, so a turn in the gap cannot be ruled out; the exit dialog was closed with one Escape and the worker left running"
    fi
    if [[ "$sid2" == "$sid" && "$st2" =~ ^(idle|waiting|shell)$ && "$past2" == "$past" ]]; then
      rc=0; stop_leftover_background "$pane" || rc=$?
    fi
    [[ $rc == 0 ]] && return 0
    [[ $rc == 2 ]] && die "$pane: 'Exit and stop tasks' confirmed, still shutting down after ${BOSS_EXIT_WAIT:-15} s; left as is"
    tmux send-keys -t "$pane" Escape
    die "$pane: a turn started between the idle check and /exit; the exit dialog was closed with one Escape and the worker left running"
  fi
  die "$pane did not exit within ${BOSS_EXIT_WAIT:-15} s (status now: $(agent_status "$pane")); left as is"
}

# The default stop: refuse a BUSY session, then Escape Escape /exit. A busy
# session must be interrupted before /exit is read: two Escapes cancel an
# in-flight turn, and one retry covers a slow first attempt.
retire_default() {
  local pane=$1 try
  assert_not_busy "$pane"
  for try in 1 2; do
    tmux send-keys -t "$pane" Escape
    sleep 1
    tmux send-keys -t "$pane" Escape
    sleep 1
    tmux send-keys -t "$pane" '/exit' Enter
    wait_for_cmd "$pane" "$SHELL_CMDS" "${BOSS_EXIT_WAIT:-30}" && break
    # Not busy (asserted above) and two Escapes sent: a dialog now is leftovers.
    local rc=0
    stop_leftover_background "$pane" || rc=$?
    [[ $rc == 0 ]] && break
    [[ $rc == 2 ]] && die "$pane: 'Exit and stop tasks' confirmed, still shutting down; left as is"
    [[ $try == 2 ]] &&
      die "$pane did not return to a shell (current: $(pane_prop "$pane" '#{pane_current_command}'))"
  done
}

# ------------------------------------------------------------ background workers

bg_py() { python3 "$BG_PY" "$@"; }

# The ledger row of bg:<jobId> into BG_SID BG_TRACK BG_OWNER BG_NAME BG_DIR
# BG_MODEL BG_AC. Fails closed, like pane_owner: tmux or the ledger unread is no
# answer, never "unowned".
bg_load() {
  local job=$1 row rc=0
  row=$(bg_py get "$job") || rc=$?
  [[ $rc != 3 ]] || die "no background worker bg:$job in any ledger"
  [[ $rc == 0 && -n "$row" ]] || die "cannot read bg:$job (boss_bg.py get failed); not touching it"
  IFS=$'\t' read -r BG_SID BG_TRACK BG_OWNER BG_NAME BG_DIR BG_MODEL BG_AC <<<"$row"
  [[ "$BG_OWNER" != "-" ]] || BG_OWNER=""
  [[ "$BG_NAME" != "-" ]] || BG_NAME=""
  [[ "$BG_DIR" != "-" ]] || BG_DIR=""
  [[ "$BG_MODEL" != "-" ]] || BG_MODEL=""
  [[ "$BG_AC" != "-" ]] || BG_AC=""
}

bg_not_foreign() {
  local job=$1
  # A caller with no pane of its own (TMUX set, TMUX_PANE not) is no owner: it is not let through.
  [[ -n "$BG_OWNER" && "$BG_OWNER" != "$BOSS_PANE" ]] || return 0
  [[ -n "$FORCE" ]] || die "bg:$job belongs to another boss (pane $BG_OWNER, track $BG_TRACK), not you (${BOSS_PANE:-no pane}).
  Ask the owner, or pass --force if they have told you to take it over."
  printf 'WARN: --force: operating on bg:%s, owned by another boss (pane %s)\n' "$job" "$BG_OWNER" >&2
}

# One claude command, its stderr with its stdout, for the caller to show if it refuses.
bg_claude() {
  # shellcheck disable=SC2086  # BOSS_CLAUDE_CMD may hold arguments
  timeout "${BOSS_BG_TIMEOUT:-90}" $CLAUDE_CMD "$@" </dev/null 2>&1
}

bg_wait_gone() {
  local sid=$1 i
  for ((i = 0; i <= ${BOSS_EXIT_WAIT:-30}; i++)); do
    bg_py live "$sid" >/dev/null || return 0
    sleep 1
  done
  return 1
}

# The same promises as the pane retire: never stop a turn in flight without
# --force, and with --require-idle only a session read idle just before the stop.
# The peer record's status stands for what the pane would show.
# Claude's own list of sessions and jobs, as JSON.
bg_agents() {
  # shellcheck disable=SC2086  # BOSS_CLAUDE_CMD may hold arguments
  timeout "${BOSS_BG_TIMEOUT:-90}" $CLAUDE_CMD agents --json --all </dev/null 2>/dev/null
}

# No record is a dead worker, or one too young to have written it: claude's own
# job list says which.
bg_gone_ok() {
  [[ -n "$REQUIRE_IDLE" ]] || return 0      # --force does not turn --require-idle off
  local pid
  pid=$(bg_agents | bg_py pid "$1") ||
    die "bg:$1 has no session record and claude agents cannot be read: not retiring (--require-idle)"
  [[ "$pid" == "-" ]] ||
    die "bg:$1 has no session record yet its process $pid runs, so it cannot be read idle: not retiring (--require-idle)"
}
bg_assert_stoppable() {
  local job=$1 row sid st pin past over t0 first_pin
  row=$(bg_py state "$job") || die "cannot read the state of bg:$job; not retiring"
  IFS=$'\t' read -r sid st pin past over <<<"$row"
  [[ -z "$EXPECT_SESSION" || "$sid" == "$EXPECT_SESSION" ]] ||
    die "bg:$job runs session $sid, not $EXPECT_SESSION: not retiring"
  [[ "$st" != gone ]] || { bg_gone_ok "$job"; return 0; }
  if [[ -z "$REQUIRE_IDLE" ]]; then
    [[ "$st" == busy ]] || return 0
    [[ -n "$FORCE" ]] && { printf 'WARN: --force: stopping bg:%s while it is BUSY; its in-flight turn is lost\n' "$job" >&2; return 0; }
    die "bg:$job is BUSY — a turn is in flight and stopping it now aborts that work.
  Wait for it to go idle, or ask it to reach a stopping point first.
  Pass --force only if the owner has said to interrupt it."
  fi
  if [[ -n "$WAIT_IDLE" ]] && still_busy "$st" "$over"; then
    t0=$SECONDS first_pin=$pin
    printf 'bg:%s is %s: retrying every %s s for up to %s s\n' "$job" "$st" "$RETRY_EVERY" "$WAIT_IDLE" >&2
    while still_busy "$st" "$over" && (( SECONDS - t0 < WAIT_IDLE )); do
      sleep "$(awk -v e="$RETRY_EVERY" -v l=$((WAIT_IDLE - (SECONDS - t0))) 'BEGIN { print (l < 0) ? 0 : (l < e) ? l : e }')"
      row=$(bg_py state "$job") || die "cannot read the state of bg:$job; not retiring"
      IFS=$'\t' read -r sid st pin past over <<<"$row"
    done
    # Another boss may have taken the track during the wait. Owner first, then the
    # status again: nothing may widen the gap between that read and the stop.
    bg_load "$job"
    bg_not_foreign "$job"
    row=$(bg_py state "$job") || die "cannot read the state of bg:$job; not retiring"
    IFS=$'\t' read -r sid st pin past over <<<"$row"
    [[ "$st" != gone ]] || { bg_gone_ok "$job"; return 0; }
    still_busy "$st" "$over" && refuse_bg "$job" "$st" "$over" " after $WAIT_IDLE s"
    [[ -z "$EXPECT_LAST" || "$pin" == "$EXPECT_LAST" || "$pin" == "$first_pin" ]] ||
      die "bg:$job ran a turn during the wait (last record $pin, expected $EXPECT_LAST): --expect-last cannot hold across --wait-idle; not retiring"
  fi
  [[ "$EXPECT_LAST" != "-" && "$pin" != "-" || -z "$EXPECT_LAST" ]] ||
    die "bg:$job: no pin to compare (expected $EXPECT_LAST, found $pin): not retiring"
  [[ -z "$EXPECT_LAST" || "$pin" == "$EXPECT_LAST" ]] ||
    die "bg:$job has new input since the check (last record $pin, expected $EXPECT_LAST): not retiring"
  if [[ "$st" == shell ]]; then
    still_busy "$st" "$over" && refuse_bg "$job" "$st" "$over"
    printf 'bg:%s: its turn is over and background work is still running; --stop-shells: stopping it ends that work\n' "$job" >&2
  elif [[ "$st" != idle ]]; then
    die "bg:$job status is '$st', not idle: not retiring (--require-idle)"
  fi
}

refuse_bg() {
  local job=$1 st=$2 over=$3 after=${4:-}
  if [[ "$st" == shell && "$over" == 1 ]]; then
    die "bg:$job: turn over, background work still running$after: not retiring (--require-idle); a Monitor waiting on CI looks exactly like this. See claude logs $job or ask the worker; --stop-shells stops it"
  fi
  die "bg:$job is still $st$after: not retiring (--require-idle)"
}

cmd_bg_retire() {
  local job=$1 out
  bg_load "$job"
  bg_not_foreign "$job"
  bg_assert_stoppable "$job"
  if ! out=$(bg_claude stop "$job"); then
    bg_py live "$BG_SID" >/dev/null && die "claude stop $job failed, the worker is left running: $out"
  fi
  bg_wait_gone "$BG_SID" || die "bg:$job is still running ${BOSS_EXIT_WAIT:-30} s after claude stop; its ledger line is kept"
  if ! out=$(bg_claude rm "$job"); then
    [[ -n "$FORCE" ]] || die "bg:$job is stopped but claude rm refused, so its ledger line is kept: $out
  Settle what it names and retire again; --force drops the line anyway."
    printf 'WARN: --force: dropping the line of bg:%s although claude rm failed: %s\n' "$job" "$out" >&2
  fi
  bg_py remove "$BG_TRACK" "$BG_SID" || die "bg:$job is gone but its ledger line could not be removed (track $BG_TRACK)"
}

# A job this run started and cannot keep. Leaves in BG_FATE what became of it.
bg_discard() {
  bg_claude stop "$1" >/dev/null || true
  if bg_claude rm "$1" >/dev/null; then BG_FATE="it was stopped and removed"; return; fi
  BG_FATE="it could NOT be removed and no ledger tracks it: run claude stop $1, then claude rm $1"
}

# Start one background worker and write its line. Leaves BG_JOB and BG_STARTED
# (its name), and BG_PID when its record showed up. No session stays
# behind when it fails.
launch_bg() {
  local dir=$1 name=$2 track=$3 model=$4 ac=$5
  local sid="" out rc=0 row n="" args i tries=${BOSS_BG_TRIES:-10}
  # No --session-id: claude ignores it with --bg (2.1.330) and picks its own.
  args=(--bg --model "$model" --effort "$WORKER_EFFORT_DEFAULT")
  # One word: --disallowedTools takes several values and would swallow the prompt.
  args+=(--disallowedTools=AskUserQuestion)
  if [[ -n "$ac" ]]; then args+=(--autocompact "$ac"); fi
  # claude's own job title, which its messages carry; the session name is agent-name's.
  if [[ -n "$name" ]]; then args+=(--name "$name"); fi
  if [[ -n "$BRIEF" ]]; then args+=(-- "$BRIEF_TEXT"); fi
  out=$(mktemp) || die "cannot make a temporary file"
  # A file, not $(...): a daemon this starts would hold the pipe open. It must not
  # hold the spawn lock either, nor pass for a session in the boss's pane.
  (
    if [[ -n "${memlock:-}" ]]; then exec {memlock}>&-; fi
    cd "$dir" && exec env -u TMUX -u TMUX_PANE -u CLAUDE_CODE_SESSION_ID \
      timeout "${BOSS_BG_TIMEOUT:-90}" $CLAUDE_CMD "${args[@]}"
  ) </dev/null >"$out" 2>&1 || rc=$?
  BG_JOB=$(sed 's/\x1b\[[0-9;]*m//g' "$out" | sed -nE 's/^[[:space:]]*backgrounded[^0-9a-f]+([0-9a-f]{8}).*/\1/p' | head -n1)
  if [[ $rc != 0 || -z "$BG_JOB" ]]; then
    local said; said=$(head -c 600 "$out"); rm -f "$out"
    local fate=""
    if [[ -n "$BG_JOB" ]]; then bg_discard "$BG_JOB"; fate="
  Job $BG_JOB had started: $BG_FATE."; fi
    die "claude started no background worker in $dir (exit $rc): ${said:-no output}$fate"
  fi
  rm -f "$out"
  for ((i = 1; i <= tries; i++)); do
    sid=$(bg_agents | bg_py sid "$BG_JOB") && break
    sid=""
    (( i == tries )) || sleep 1
  done
  if [[ -z "$sid" ]]; then
    bg_discard "$BG_JOB"
    die "claude agents does not say which session job $BG_JOB is, so it could not be recorded: $BG_FATE"
  fi
  # At once, so the naming hook finds the assignment and tells the worker that name.
  if [[ -n "$name" ]] && command -v agent-name >/dev/null; then agent-name set "$sid" "$name" >/dev/null 2>&1 || true; fi
  BG_PID="" BG_SOCK=""
  for ((i = 1; i <= tries; i++)); do
    if row=$(bg_py live "$sid"); then
      IFS=$'\t' read -r BG_PID n BG_SOCK <<<"$row"
      [[ "$n" == "-" ]] || break          # "-": still claude's own label
    fi
    (( i == tries )) || sleep 1
  done
  [[ -n "$BG_PID" ]] || printf 'WARN: bg:%s has no peer record yet; see claude logs %s\n' "$BG_JOB" "$BG_JOB" >&2
  [[ "$n" != "-" ]] || n=""
  if command -v agent-name >/dev/null; then
    local given; given=$(agent-name get "$sid" 2>/dev/null) || given=""
    n=${given:-$n}
  fi
  BG_STARTED=${n:-$name}       # empty when nothing named it; never a made-up name
  if ! bg_py add "$track" "$sid" "$BG_JOB" "$BG_STARTED" "$dir" "$model" "$ac" "${BG_SOCK:--}"; then
    bg_discard "$BG_JOB"
    die "cannot write the ledger of track $track for the worker just started: $BG_FATE"
  fi
  if [[ -n "$name" && "$BG_STARTED" != "$name" ]]; then
    printf 'WARN: bg:%s is %s, not the %s asked for\n' "$BG_JOB" "$BG_STARTED" "$name" >&2
  fi
}

# The ledger and the restart read a folder back as one tab-separated line, and claude's
# "backgrounded <id>" line is found line by line: neither keeps a folder name with a tab or newline.
bg_dir_ok() {
  [[ "$1" != *[$'\t\n']* ]] || die "the folder name holds a tab or a newline, which a background worker's ledger line cannot keep: $(printf '%q' "$1")"
}

spawn_bg() {
  local dir=$1 name=$2 track memlock=
  [[ -n "$BOSS_PANE" ]] || die "spawn --bg needs a boss pane (TMUX_PANE is unset)"
  bg_dir_ok "$dir"
  local rc=0
  track=$(bg_py track "$BOSS_PANE") || rc=$?
  [[ $rc != 5 ]] || die "a newer boss (pane $track) has taken this track over: a worker started here would be given to it. Ask it, or register a track of your own"
  [[ $rc == 0 ]] ||
    die "this boss has no track, so a background worker would have no ledger: boss-marker register <track> first"
  take_spawn_lock
  # A newer boss may have taken the track while this spawn queued for the lock.
  rc=0; bg_py track "$BOSS_PANE" >/dev/null || rc=$?
  [[ $rc != 5 ]] || die "a newer boss took this track over while the spawn waited for its lock: nothing was started"
  launch_bg "$dir" "$name" "$track" "${MODEL:-$WORKER_MODEL_DEFAULT}" "$AUTOCOMPACT"
  if [[ -n "$BG_PID" ]]; then
    python3 "$(dirname "${BASH_SOURCE[0]}")/memfloor.py" settle --boss "$BOSS_PANE" \
      --pid "$BG_PID" --timeout "${BOSS_SPAWN_SETTLE:-30}" || true
  fi
  exec {memlock}>&-
  printf 'bg:%s\t%s\n' "$BG_JOB" "${BG_STARTED:-unnamed}"
}

# A window for the owner to type in. It runs `claude attach`, a view of the same session, so the
# worker, its name and its ledger line do not change; closing the window leaves it running.
cmd_attach() {
  local arg=${1:-} job
  [[ -n "$arg" ]] || die "usage: attach <bg:jobId|name>"
  if [[ "$arg" == bg:* ]]; then job=${arg#bg:}; else
    local rc=0
    job=$(bg_py job "$arg") || rc=$?
    [[ $rc != 3 ]] || die "no background worker named $arg in any ledger"
    [[ $rc != 4 ]] || die "more than one background worker is named $arg: use bg:<jobId> (list shows it)"
    [[ $rc == 0 && -n "$job" ]] || die "cannot read the ledgers (boss_bg.py job failed)"
  fi
  bg_load "$job"
  [[ -n "$BOSS_PANE" || -z "$BG_OWNER" || -n "$FORCE" ]] ||
    die "bg:$job belongs to another boss (pane $BG_OWNER) and this session has no pane of its own to compare: pass --force if the owner has told you to take it over"
  bg_not_foreign "$job"
  local live_rec live_name
  live_rec=$(bg_py live "$BG_SID") || die "bg:$job has no live session record: it may have ended or may still be starting. Check claude agents before anything else; attach opens a window only on a live one"
  live_name=$(printf '%s' "$live_rec" | cut -f2)
  [[ "$live_name" != - ]] || live_name=
  # shellcheck disable=SC2086  # BOSS_CLAUDE_CMD may hold arguments
  tmux new-window -a ${BOSS_PANE:+-t "$BOSS_PANE"} -n "${live_name:-${BG_NAME:-$job}}" "$CLAUDE_CMD attach $job" >/dev/null ||
    die "tmux opened no window; the owner can type: claude attach $job"
  printf 'claude attach %s\n' "$job"
}

cmd_who() {
  local rc=0 out
  out=$(bg_py who "${1:-}") || rc=$?
  [[ $rc != 3 ]] || die "${1:-?} is not a ledger background worker"
  [[ $rc == 0 ]] || die "cannot read the ledgers (boss_bg.py who failed)"
  printf '%s\n' "$out"
}

cmd_bg_restart() {
  local job=$1 dir name track model ac memlock=
  bg_load "$job"
  bg_not_foreign "$job"
  dir=$BG_DIR name=$BG_NAME track=$BG_TRACK model=${MODEL:-${BG_MODEL:-$WORKER_MODEL_DEFAULT}} ac=$BG_AC
  [[ -n "$dir" ]] || die "bg:$job: its folder holds a tab or a newline, or none is recorded, so it could not be started again; not retiring"
  [[ -d "$dir" ]] || die "bg:$job: its folder $dir is gone, so it could not be started again; not retiring"
  # As a spawn does, and before the old worker goes: a refusal leaves it running. Under
  # --wait-idle the lock would be held for the whole wait and starve every other boss's spawn,
  # so there only the floor is checked now and the lock is taken once the old worker is gone.
  if [[ -n "$WAIT_IDLE" ]]; then
    python3 "$(dirname "${BASH_SOURCE[0]}")/memfloor.py" check --boss "$BOSS_PANE" || die "restart refused (memory floor)"
    cmd_bg_retire "$job"
    take_spawn_lock
  else
    take_spawn_lock
    cmd_bg_retire "$job"
  fi
  printf 'retired bg:%s; starting %s again in %s\n' "$job" "${name:-the worker}" "$dir" >&2
  launch_bg "$dir" "$name" "$track" "$model" "$ac"
  if [[ -n "$BG_PID" ]]; then
    python3 "$(dirname "${BASH_SOURCE[0]}")/memfloor.py" settle --boss "$BOSS_PANE" \
      --pid "$BG_PID" --timeout "${BOSS_SPAWN_SETTLE:-30}" || true
  fi
  exec {memlock}>&-
  printf 'restarted bg:%s as bg:%s in %s as %s\n' "$job" "$BG_JOB" "$dir" "${BG_STARTED:-an unnamed session}"
}

cmd_retire() {
  local target=${1:-} kill_flag=${2:-}
  [[ -n "$target" ]] || die "usage: retire <pane-id> [--kill]"
  if [[ "$target" == bg:* ]]; then          # --kill has no pane to kill
    cmd_bg_retire "${target#bg:}"
    printf 'retired %s\n' "$target"
    return
  fi
  local pane; pane=$(resolve_pane "$target")

  if [[ $(pane_prop "$pane" '#{pane_current_command}') =~ ^(claude|node)$ ]]; then
    if [[ -n "$REQUIRE_IDLE" ]]; then
      retire_require_idle "$pane"
    else
      retire_default "$pane"
    fi
    prompt_visible "$pane" || printf 'WARN: %s reports a shell but no prompt is drawn\n' "$pane" >&2
  elif [[ -n "$EXPECT_SESSION" ]]; then
    die "$pane is not running Claude, so it cannot be session $EXPECT_SESSION: not retiring"
  fi

  if [[ "$kill_flag" == "--kill" ]]; then
    tmux kill-pane -t "$pane"
    printf 'killed %s\n' "$pane"
  else
    tmux set-option -pu -t "$pane" @worker_role 2>/dev/null || true
    tmux set-option -pu -t "$pane" @worker_autocompact 2>/dev/null || true   # a ticket's window, not the pane's
    tmux set-option -pu -t "$pane" @custom_title 2>/dev/null || true   # the "[concierge]" label goes with the role
    printf 'retired %s (pane kept)\n' "$pane"
  fi
}

cmd_restart() {
  local target=${1:-}
  [[ -n "$target" ]] || die "usage: restart <pane-id>"
  if [[ "$target" == bg:* ]]; then cmd_bg_restart "${target#bg:}"; return; fi
  local pane dir
  pane=$(resolve_pane "$target")
  dir=$(pane_prop "$pane" '#{pane_current_path}')
  local keep; keep=$(agent_name "$pane")
  ROLE=$(pane_prop "$pane" '#{@worker_role}' 2>/dev/null || true)
  AUTOCOMPACT=$(pane_prop "$pane" '#{@worker_autocompact}' 2>/dev/null || true)
  cmd_retire "$pane" >/dev/null
  if [[ -n "$ROLE" ]]; then tmux set-option -p -t "$pane" @worker_role "$ROLE"; fi
  if [[ -n "$AUTOCOMPACT" ]]; then tmux set-option -p -t "$pane" @worker_autocompact "$AUTOCOMPACT"; fi
  local sid; sid=$(preassign_name "$keep")
  launch_claude "$pane" "$dir" "$sid"
  # A recycled worker keeps its name: the owner tracks the pane by the name on it,
  # and a restart that renames the worker loses them the thread.
  if [[ -n "$keep" && "$keep" != "-" && -z "$sid" ]]; then
    for _ in 1 2 3 4 5 6; do
      local n; n=$(agent_name "$pane"); [[ -n "$n" && "$n" != "-" ]] && break; sleep 2
    done
    set_agent_name "$pane" "$keep" >/dev/null
  fi
  settle_name "$pane" "$keep"
  printf 'restarted %s in %s as %s\n' "$pane" "$dir" "$SETTLED_NAME"
}

cmd_move() {
  local target=${1:-} dir=${2:-}
  [[ -n "$target" && -n "$dir" ]] || die "usage: move <pane-id> <new-project-dir>"
  [[ -d "$dir" ]] || die "not a directory: $dir"
  dir=$(cd "$dir" && pwd)
  local pane; pane=$(resolve_pane "$target")
  local keep; keep=$(agent_name "$pane")
  ROLE=$(pane_prop "$pane" '#{@worker_role}' 2>/dev/null || true)
  AUTOCOMPACT=$(pane_prop "$pane" '#{@worker_autocompact}' 2>/dev/null || true)
  cmd_retire "$pane" >/dev/null
  if [[ -n "$ROLE" ]]; then tmux set-option -p -t "$pane" @worker_role "$ROLE"; fi
  if [[ -n "$AUTOCOMPACT" ]]; then tmux set-option -p -t "$pane" @worker_autocompact "$AUTOCOMPACT"; fi
  local sid; sid=$(preassign_name "$keep")
  launch_claude "$pane" "$dir" "$sid"
  if [[ -n "$keep" && "$keep" != "-" && -z "$sid" ]]; then
    for _ in 1 2 3 4 5 6; do
      local n; n=$(agent_name "$pane"); [[ -n "$n" && "$n" != "-" ]] && break; sleep 2
    done
    set_agent_name "$pane" "$keep" >/dev/null
  fi
  settle_name "$pane" "$keep"
  printf 'moved %s to %s as %s\n' "$pane" "$dir" "$SETTLED_NAME"
}

# The roster: boss-panes.py list prints it, one row per pane and per background worker, and under a pane
# that more than one live session names, a line saying who else is there.
cmd_list() {
  local mine=""
  [[ "${1:-}" == "--mine" ]] && mine="--mine"
  python3 "$PANES_PY" list --boss "$BOSS_PANE" $mine
}

# who reads the ledger and the peer records only, so a session outside tmux may ask it; inside tmux it
# goes through self_register like every other command.
if [[ -z "${TMUX:-}" && "${1:-}" == who ]]; then shift; cmd_who "$@"; exit 0; fi

[[ -n "${TMUX:-}" ]] || die "not running inside tmux"

self_register

case "${1:-}" in
  spawn)   shift; cmd_spawn "$@" ;;
  claim)   shift; cmd_claim "$@" ;;
  retire)  shift; cmd_retire "$@" ;;
  restart) shift; cmd_restart "$@" ;;
  move)    shift; cmd_move "$@" ;;
  list)    shift; cmd_list "$@" ;;
  attach)  shift; cmd_attach "$@" ;;
  who)     shift; cmd_who "$@" ;;
  ctx)     shift; python3 "$PANES_PY" "$@" ;;
  *) die "usage: $(basename "$0") {spawn <dir> [name] [--bg [--brief F]] [--model M] [--autocompact S] [--concierge] | claim <pane> [name] [--concierge] | retire <pane|bg:job> [--kill] | restart <pane|bg:job> | attach <bg:job|name> | who <from> | move <pane> <dir> | list [--mine] | ctx [pane]} [--force] [--require-idle [--expect-session S] [--expect-last U] [--wait-idle SECONDS] [--stop-shells]]" ;;
esac
