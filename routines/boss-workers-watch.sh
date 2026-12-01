#!/usr/bin/env bash
# boss-workers-watch (body) — fired by boss-workers-watch.timer, every minute.
#
# External watchdog for Claude sessions: tmux panes (boss + workers) and the
# background workers (`claude --bg`) of a track's ledger.
# The /boss skill's Phase D is deliberately event-driven: a worker that dies on
# an API error emits no event, so nothing re-invokes the boss — and after a
# blackout the boss is usually frozen on the same error. So this check lives
# OUTSIDE Claude entirely: pure bash + tmux, no LLM anywhere in the detection
# path, because the failure it exists to catch is "the Claude API is down".
#
# Detects, per claude/node pane (last 40 visible lines) and per background
# worker (the screen its `claude logs` stream draws, boss-bg-screen.py):
#   api-error          error banner, not retrying        → alert after 2 runs
#   api-retrying       auto-retry in progress            → alert after 5 runs
#   permission-prompt  a tool-permission dialog waiting  → alert after 2 runs
#   frozen             "esc to interrupt" shown but pane
#                      content identical across runs     → alert after 3 runs
#   at-shell           a pane with @worker_name back at
#                      a shell (crashed or retired)      → alert after 2 runs
#   gone               a background worker's ledger line stands but its
#                      session does not (retiring removes
#                      the line)                          → alert after 2 runs
#   unreadable         a background worker whose `claude logs` gave nothing
#                      (claude missing, hung, a blank screen) in 5 runs in a row
#
# Alerts once per pane+condition (Slack #claude-ops + desktop notify-send, the
# latter works even with no internet), posts a recovery note when it clears.
# Silent and cheap on the healthy path. See boss-workers-watch.md.
#
# Test hooks — the alerting path must be exercisable without a real incident:
#   DRY_RUN=1            print what would be sent, send nothing; state is
#                        written only if WATCH_STATE_DIR is also overridden
#   WATCH_STATE_DIR=<d>  use a scratch state dir (lets tests exercise the
#                        consecutive-run counters without touching real state)
#   FAKE_PANES=<file>    substitute `tmux list-panes` output (same TSV fields:
#                        id, index, command, path, @worker_role or -, @worker_name)
#   FAKE_CAP_DIR=<dir>   substitute captures: <dir>/<pane-id-without-%>.txt
set -uo pipefail

DRY_RUN="${DRY_RUN:-}"
FAKE_PANES="${FAKE_PANES:-}"
FAKE_CAP_DIR="${FAKE_CAP_DIR:-}"
# `claude logs` needs the native install's directory, which a unit's PATH may lack.
PATH="$PATH:$HOME/.local/bin"

# Code sits beside this script (the plugin); state and logs are state, so they
# stay in the Claude config dir and survive a plugin reinstall.
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CFG="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
ROUTINES="${BOSS_ROUTINE_STATE:-$CFG/routines}"
STATE_DIR="${WATCH_STATE_DIR:-$ROUTINES/state}"
STATE="$STATE_DIR/boss-workers-watch.state"    # pane <TAB> cond <TAB> count <TAB> alerted
HASHES="$STATE_DIR/boss-workers-watch.hashes"  # pane <TAB> md5-of-capture
UNREAD="$STATE_DIR/boss-workers-watch.unread"  # bg id <TAB> runs unread in a row <TAB> alerted
LOG="$ROUTINES/logs/boss-workers-watch.log"
mkdir -p "$STATE_DIR" "$ROUTINES/logs"
touch "$STATE" "$HASHES" "$UNREAD"

# A per-minute watchdog must keep its own log bounded.
if [ -f "$LOG" ] && [ "$(stat -c%s "$LOG" 2>/dev/null || echo 0)" -gt 524288 ]; then
    tail -n 300 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"
fi
[ -z "$DRY_RUN" ] && exec >> "$LOG" 2>&1

panes_list() {
    if [ -n "$FAKE_PANES" ]; then cat "$FAKE_PANES"; return; fi
    tmux list-panes -a \
        -F $'#{pane_id}\t#{pane_index}\t#{pane_current_command}\t#{pane_current_path}\t#{?@worker_role,#{@worker_role},-}\t#{@worker_name}' \
        2>/dev/null
}

# The background workers as panes_list rows, from the same fleet view the boss
# reads: id "bg:<jobId>", command "bg" while its session is live, else "gone".
# No tmux is asked, so they are watched with no tmux server too.
bg_list() {
    python3 -I - "$HERE/../skills/boss" "$CFG" <<'PY'
import re, sys
sys.path.insert(0, sys.argv[1])
import fleet, registry

def field(v):
    return re.sub(r"[\t\r\n]", " ", v) or "-"

for s in fleet.view(fleet.MemoryTmux([]), registry.live(sys.argv[2]), sys.argv[2]):
    # The id reaches `claude logs` as an argument: a plain word only.
    if s.job:
        p = s.pane
        print("\t".join(["bg:" + s.job, "-", p.command, field(p.path), field(p.role), p.mirror.replace("\t", " ")]))
PY
}

# Fails when there is nothing to read, so an unanswered `claude logs` is not
# taken for a healthy screen. Status 2: not asked at all, the run's time was spent;
# 1: asked and nothing came.
bg_capture() {  # $1=jobId
    local out
    # Reads are sequential and each may hang: stop in time for the alerts and the state.
    [ "$SECONDS" -lt "${BOSS_WATCH_BG_BUDGET:-30}" ] || return 2
    out=$(set -o pipefail; timeout -k 2 5 claude logs "$1" 2>/dev/null \
          | timeout -k 2 5 python3 -I "$HERE/boss-bg-screen.py") || return 1
    [ -n "$out" ] && printf '%s' "$out"
}

capture() {
    if [ -n "$FAKE_CAP_DIR" ]; then cat "$FAKE_CAP_DIR/${1#%}.txt" 2>/dev/null; return; fi
    tmux capture-pane -p -t "$1" -S -40 2>/dev/null
}

threshold_for() {
    case "$1" in
        api-retrying) echo 5 ;;   # auto-retry usually heals; only a storm matters
        frozen)       echo 3 ;;
        *)            echo 2 ;;   # one noisy sample is not an incident
    esac
}

PANES=$(panes_list)
# Workers with a screen count not yet alerted first, then those whose reads keep failing, so a
# hung read ahead of one cannot delay its alert; the rest shuffled, so when hung reads spend the run's time another is last next minute.
BG=$(bg_list | shuf)
if [ -n "$BG" ]; then
    PENDING=$(awk -F'\t' '$4==0{print $1}' "$STATE")
    UNREADING=$(awk -F'\t' '$3==0{print $1}' "$UNREAD")
    BG=$(awk -F'\t' -v pending="$PENDING" -v unreading="$UNREADING" '
            BEGIN{n=split(pending,a,"\n"); for(i=1;i<=n;i++) p[a[i]]=1
                  n=split(unreading,a,"\n"); for(i=1;i<=n;i++) u[a[i]]=1}
            {print ($1 in p ? "0" : ($1 in u ? "1" : "2")) "\t" $0}' <<<"$BG" | sort -s -k1,1 | cut -f2-)
fi
[ -n "$BG" ] && PANES+="${PANES:+$'\n'}$BG"
if [ -z "$PANES" ]; then
    # No pane and no background worker — nothing to watch, stay silent.
    exit 0
fi

NEW_STATE=""
NEW_HASHES=""
NEW_UNREAD=""
ALERTS=""
RECOVERIES=""

while IFS=$'\t' read -r id idx cmd path role name; do
    [ -n "$id" ] || continue
    cond="none"
    cap=""

    # A background row is known by its id, never by the command: a pane may run a program
    # named "bg", "gone" or anything else the script calls a ledger row.
    kind="$cmd"
    if [[ "$id" == bg:* ]]; then
        kind="ledger-$cmd"
    else
        kind="pane-$cmd"
    fi

    if [[ "$kind" == "pane-claude" || "$kind" == "pane-node" || "$kind" == "ledger-bg" ]]; then
        if [ "$kind" != "ledger-bg" ]; then
            cap=$(capture "$id")
        else
            cap=$(bg_capture "${id#bg:}"); rc=$?
            if [ "$rc" -ne 0 ]; then
                # Unread this run: keep an alerted condition, claim neither way. A count
                # not yet alerted starts over: its samples would not be consecutive.
                line=$(awk -F'\t' -v p="$id" '$1==p && $4==1{print; exit}' "$STATE")
                if [ -n "$line" ]; then
                    NEW_STATE+="$line"$'\n'
                    line=$(awk -F'\t' -v p="$id" '$1==p{print; exit}' "$HASHES")
                    [ -n "$line" ] && NEW_HASHES+="$line"$'\n'
                fi
                # A read that was asked and gave nothing, run after run, is a finding of its
                # own; one never asked (the run's time was spent) says nothing of the worker.
                uline=$(awk -F'\t' -v p="$id" '$1==p{print; exit}' "$UNREAD")
                ucount=$(cut -f2 <<<"$uline"); ualerted=$(cut -f3 <<<"$uline")
                if [ "$rc" -eq 2 ]; then
                    [ -n "$uline" ] && NEW_UNREAD+="$uline"$'\n'
                else
                    ucount=$(( ${ucount:-0} + 1 ))
                    ualerted="${ualerted:-0}"
                    if [ "$ualerted" = "0" ] && [ "$ucount" -ge 5 ]; then
                        ALERTS+="• bg ${id#bg:}${name:+ ($name)} — ${path##*/}: *unreadable* (${ucount} min) — claude logs gave nothing"$'\n'
                        ualerted=1
                    fi
                    NEW_UNREAD+="$id"$'\t'"$ucount"$'\t'"$ualerted"$'\n'
                fi
                continue
            fi
            uline=$(awk -F'\t' -v p="$id" '$1==p && $3==1{print; exit}' "$UNREAD")
            [ -n "$uline" ] && RECOVERIES+="• bg ${id#bg:}${name:+ ($name)} — ${path##*/}: recovered (was unreadable)"$'\n'
        fi
        hash=$(printf '%s' "$cap" | md5sum | cut -d' ' -f1)
        prev_hash=$(awk -F'\t' -v p="$id" '$1==p{print $2}' "$HASHES")
        NEW_HASHES+="$id"$'\t'"$hash"$'\n'
        # A live dialog sits at the bottom of the screen. Wraps on a narrow pane split a
        # phrase over two lines, so the capture is joined into one.
        dialog_cap=$(tr -s '[:space:]' ' ' <<<"$cap")
        dialog_foot="$dialog_cap"

        # Case-sensitive on purpose: the TUI banner says "API Error"; a
        # transcribed conversation about "an API error" (lowercase) must not
        # trigger. Screen-scraping can never be perfect — a chat quoting the
        # exact banner still matches — but the damage is bounded: one
        # aggregated alert per pane+condition, then silence.
        if grep -qE 'Retrying in [0-9]+' <<<"$cap"; then
            cond="api-retrying"
        elif grep -qE 'API Error|overloaded_error|rate_limit_error|Request timed out|Connection (error|failed|refused)|fetch failed|ECONNREFUSED|OAuth token has expired' <<<"$cap"; then
            cond="api-error"
        elif grep -qE 'Do you want to (proceed|allow|make this edit|create|run)|Yes, and (always|don.t ask|switch to)' <<<"$dialog_cap" \
             || grep -qE 'Yes, I trust this folder|Tab to amend' <<<"$dialog_foot"; then
            cond="permission-prompt"
        elif grep -qE '❯ 1\. Yes' <<<"$cap"; then
            cond="permission-prompt"
        elif grep -qE 'esc to interrupt' <<<"$cap" && [ -n "$prev_hash" ] && [ "$hash" = "$prev_hash" ]; then
            # Mid-turn the TUI spinner redraws constantly; identical content
            # across whole runs means the session is wedged, not thinking.
            cond="frozen"
        fi
    elif [[ "$id" != bg:* ]] && [ -n "$name" ] && [[ "$cmd" =~ ^(bash|zsh|fish|sh|dash)$ ]]; then
        # A named worker pane back at a shell: crashed, or retired without
        # cleanup. Worth one alert either way; the boss knows which it was.
        cond="at-shell"
    elif [ "$kind" = "ledger-gone" ]; then
        # An unreadable alert stands until the worker reads again, whatever the session did meanwhile.
        uline=$(awk -F'\t' -v p="$id" '$1==p && $3==1{print; exit}' "$UNREAD")
        [ -n "$uline" ] && NEW_UNREAD+="$uline"$'\n'
        cond="gone"
    fi

    prev_line=$(awk -F'\t' -v p="$id" '$1==p{print; exit}' "$STATE")
    prev_cond=$(cut -f2 <<<"$prev_line")
    prev_count=$(cut -f3 <<<"$prev_line")
    prev_alerted=$(cut -f4 <<<"$prev_line")
    label="pane $idx"
    [[ "$id" == bg:* ]] && label="bg ${id#bg:}"
    label+="${name:+ ($name)} — ${path##*/}"

    if [ "$cond" = "none" ]; then
        if [ "${prev_alerted:-0}" = "1" ]; then
            RECOVERIES+="• $label: recovered (was ${prev_cond})"$'\n'
        fi
        continue  # no state line kept for healthy panes
    fi

    if [ "$cond" = "${prev_cond:-}" ]; then
        count=$(( ${prev_count:-0} + 1 ))
        alerted="${prev_alerted:-0}"
    else
        count=1
        alerted=0
    fi

    if [ "$alerted" = "0" ] && [ "$count" -ge "$(threshold_for "$cond")" ]; then
        # A pane back at a shell was not captured above; a bg id is never asked of tmux.
        [ -n "$cap" ] || [[ "$id" == bg:* ]] || cap=$(capture "$id")
        detail=$(grep -E 'API Error|overloaded_error|rate_limit_error|Retrying in|Request timed out|Connection|Do you want' \
                 <<<"$cap" | tail -2 | sed 's/^[[:space:]]*//')
        ALERTS+="• $label: *${cond}* (${count} min)${detail:+ — ${detail}}"$'\n'
        alerted=1
    fi
    NEW_STATE+="$id"$'\t'"$cond"$'\t'"$count"$'\t'"$alerted"$'\n'
done <<<"$PANES"

notify() {  # $1=text (Slack mrkdwn)
    if [ -n "$DRY_RUN" ]; then
        printf 'DRY_RUN: would notify:\n%s\n' "$1"
        return
    fi
    # Desktop first: it works even when the network (and Slack) is down,
    # which is exactly the blackout scenario this watchdog exists for.
    notify-send -u critical "Claude workers watch" "$(sed 's/\*//g' <<<"$1")" 2>/dev/null || true
    if [ -f "${BOSS_SLACK_ENV:-$HOME/.config/tiroir/slack.env}" ]; then
        # shellcheck disable=SC1091
        source "${BOSS_SLACK_ENV:-$HOME/.config/tiroir/slack.env}"
        payload=$(python3 -c 'import json,sys; print(json.dumps({"channel": sys.argv[1], "text": sys.argv[2]}))' \
                  "$SLACK_CHANNEL_ID" "$1")
        curl -s --max-time 10 -X POST https://slack.com/api/chat.postMessage \
            -H "Authorization: Bearer $SLACK_BOT_TOKEN" \
            -H 'Content-type: application/json' \
            -d "$payload" > /dev/null || true
    fi
}

if [ -n "$ALERTS" ]; then
    echo "=== $(date -Is) alerting ==="
    printf '%s' "$ALERTS"
    notify ":rotating_light: Claude worker sessions need attention:"$'\n'"$ALERTS"
fi
if [ -n "$RECOVERIES" ]; then
    echo "=== $(date -Is) recovered ==="
    printf '%s' "$RECOVERIES"
    notify ":white_check_mark: Claude worker sessions recovered:"$'\n'"$RECOVERIES"
fi

# DRY_RUN must not advance the real counters (it would mark conditions as
# alerted without anyone having been told) — but with a scratch state dir the
# write is exactly what lets a test exercise the consecutive-run logic.
if [ -z "$DRY_RUN" ] || [ -n "${WATCH_STATE_DIR:-}" ]; then
    printf '%s' "$NEW_STATE"  > "$STATE"
    printf '%s' "$NEW_HASHES" > "$HASHES"
    printf '%s' "$NEW_UNREAD" > "$UNREAD"
fi

# Reap the per-session state of sessions that are gone. The SessionEnd hook
# does this for an orderly exit; a crash leaves no SessionEnd, which is why the
# sweep exists here as well. boss-reap.py only ever removes a file whose NAME
# carries a session UUID, and spares anything touched in the last 30 minutes,
# so a file with no session id and a session that has only just started are both safe.
BOSS_REAP="${BOSS_REAP:-$HERE/../skills/boss/boss-reap.py}"
if [ -x "$BOSS_REAP" ]; then
    reaped=$(python3 "$BOSS_REAP" --sweep ${DRY_RUN:+--dry-run} 2>&1) || true
    [ -n "$reaped" ] && { echo "=== $(date -Is) reaped stale boss state ==="; printf '%s\n' "$reaped"; }
fi
exit 0
