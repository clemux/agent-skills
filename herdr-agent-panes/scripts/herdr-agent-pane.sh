#!/usr/bin/env bash
# Split a herdr pane and launch a Claude Code agent in it, optionally routed at a
# local Anthropic-compatible server. Prints pane id, agent name, model and session id.
set -euo pipefail

usage() {
    cat <<'EOF'
Usage: herdr-agent-pane.sh --name NAME [options] [-- claude-args...]

Options:
  --name NAME          Agent name; the handle for every later herdr command (required)
  --direction DIR      right (side by side) or down (stacked)        [default: right]
  --pane ID            Pane to split                       [default: $HERDR_PANE_ID]
  --cwd PATH           Working directory for the new pane           [default: $PWD]
  --ratio FLOAT        Split ratio passed through to herdr
  --model MODEL        Hosted alias (sonnet/opus/haiku) or explicit model id.
                       With --base-url, defaults to the server's first served model.
  --base-url URL       Route at a local Anthropic-compatible server (llama.cpp, ...)
  --auth-token TOKEN   Token sent to that server; local servers ignore it [default: local]
  --prompt TEXT        Submit this prompt once the agent is ready
  --focus              Focus the new pane                    [default: keep focus]
  -h, --help           Show this help

Everything after -- is passed to the claude command line.

Requires: herdr, jq. curl is required only with --base-url.
EOF
}

name=""
direction="right"
pane_id="${HERDR_PANE_ID:-}"
cwd="$PWD"
ratio=""
model=""
base_url=""
auth_token="local"
prompt=""
focus="--no-focus"
claude_args=()

while [ $# -gt 0 ]; do
    case "$1" in
        --name) name="$2"; shift 2 ;;
        --direction) direction="$2"; shift 2 ;;
        --pane) pane_id="$2"; shift 2 ;;
        --cwd) cwd="$2"; shift 2 ;;
        --ratio) ratio="$2"; shift 2 ;;
        --model) model="$2"; shift 2 ;;
        --base-url) base_url="$2"; shift 2 ;;
        --auth-token) auth_token="$2"; shift 2 ;;
        --prompt) prompt="$2"; shift 2 ;;
        --focus) focus="--focus"; shift ;;
        -h|--help) usage; exit 0 ;;
        --) shift; claude_args=("$@"); break ;;
        *) echo "herdr-agent-pane: unknown option: $1" >&2; usage >&2; exit 2 ;;
    esac
done

die() { echo "herdr-agent-pane: $*" >&2; exit 1; }

[ -n "$name" ] || die "--name is required"
case "$direction" in
    right|down) ;;
    *) die "--direction must be right or down (got: $direction)" ;;
esac
command -v herdr >/dev/null 2>&1 || die "herdr not found on PATH"
command -v jq >/dev/null 2>&1 || die "jq not found on PATH"

if [ -z "$pane_id" ]; then
    pane_id=$(herdr pane current | jq -r '.result.pane.pane_id // empty')
    [ -n "$pane_id" ] || die "could not determine the current pane; pass --pane ID"
fi

env_args=()

if [ -n "$base_url" ]; then
    command -v curl >/dev/null 2>&1 || die "curl not found on PATH (needed for --base-url)"
    base_url="${base_url%/}"

    if [ -z "$model" ]; then
        model=$(curl -fsS --max-time 10 "$base_url/v1/models" | jq -r '.data[0].id // empty') \
            || die "could not read $base_url/v1/models; is the server running?"
        [ -n "$model" ] || die "no model served at $base_url; pass --model"
    fi

    probe=$(curl -s -o /dev/null -w '%{http_code}' --max-time 30 \
        -X POST "$base_url/v1/messages" -H 'content-type: application/json' \
        --data-binary "$(jq -nc --arg m "$model" \
            '{model: $m, max_tokens: 8, messages: [{role: "user", content: "hi"}]}')") || probe="000"
    [ "$probe" = "200" ] \
        || die "$base_url/v1/messages returned $probe; the server must speak the Anthropic Messages API"

    # Every tier alias must resolve locally: background and subagent calls route
    # through them, and an unset one reaches for a hosted model the server lacks.
    env_args=(
        --env "ANTHROPIC_BASE_URL=$base_url"
        --env "ANTHROPIC_AUTH_TOKEN=$auth_token"
        --env "ANTHROPIC_MODEL=$model"
        --env "ANTHROPIC_DEFAULT_OPUS_MODEL=$model"
        --env "ANTHROPIC_DEFAULT_SONNET_MODEL=$model"
        --env "ANTHROPIC_DEFAULT_HAIKU_MODEL=$model"
        --env "ANTHROPIC_SMALL_FAST_MODEL=$model"
        --env "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1"
    )
fi

[ -n "$model" ] && claude_args=(--model "$model" ${claude_args[@]+"${claude_args[@]}"})

split_args=(pane split "$pane_id" --direction "$direction" --cwd "$cwd" "$focus")
[ -n "$ratio" ] && split_args+=(--ratio "$ratio")

new_pane=$(herdr "${split_args[@]}" ${env_args[@]+"${env_args[@]}"} \
    | jq -r '.result.pane.pane_id // empty')
[ -n "$new_pane" ] || die "pane split failed"

# The split returns before the pane's shell reaches its prompt, and agent start
# refuses a pane that is not yet an available shell. Retry that specific failure.
started=""
start_err=""
for _ in $(seq 1 40); do
    if started=$(herdr agent start "$name" --kind claude --pane "$new_pane" \
        -- ${claude_args[@]+"${claude_args[@]}"} 2>&1); then
        break
    fi
    start_err="$started"
    started=""
    case "$start_err" in
        *agent_pane_busy*) sleep 0.5 ;;
        *) break ;;
    esac
done

if [ -z "$started" ]; then
    herdr pane close "$new_pane" >/dev/null 2>&1 || true
    die "agent start failed in $new_pane (pane closed): $start_err"
fi

session=$(printf '%s' "$started" | jq -r '.result.agent.agent_session.value // "unknown"')

if [ -n "$prompt" ]; then
    # agent start reports ready before the TUI accepts a submission, so the text can
    # land in the input box unsent. --wait detects that (agent_prompt_stalled); an
    # Enter keypress submits what is already typed rather than duplicating it.
    if ! herdr agent prompt "$name" "$prompt" --wait --until working --timeout 20000 >/dev/null 2>&1
    then
        herdr agent send-keys "$name" enter >/dev/null 2>&1 || true
        herdr agent wait "$name" --until working --timeout 20000 >/dev/null 2>&1 \
            || echo "herdr-agent-pane: warning: prompt may not have been submitted;" \
                    "check with: herdr agent read $name" >&2
    fi
fi

printf 'pane %s  agent %s  model %s  session %s\n' \
    "$new_pane" "$name" "${model:-<session default>}" "$session"
