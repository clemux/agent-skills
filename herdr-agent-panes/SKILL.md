---
name: herdr-agent-panes
description: Split the current herdr terminal pane (right or down) and run a delegated Claude Code agent in it, on a hosted Claude model or on a local Anthropic-compatible server such as llama.cpp or Ollama. Use when the user asks to split the pane, run or open something in a new pane, delegate work to another agent instance, hand a task to a named model ("do X with sonnet", "spawn an opus session"), or says "use the local LLM" / "use the local model" to do, implement, or review work. Also use to prompt, watch, read back, review, or close a delegated pane.
---

# Herdr Agent Panes

Delegate work to a second Claude Code instance running in a split pane, driven entirely from the
command line through `herdr`. The parent agent keeps its own context; the child gets a fresh one.

Requires the `herdr` CLI on `PATH` and a running herdr session. Inside a herdr pane,
`$HERDR_PANE_ID` names the current pane — use it rather than `--current`, which follows whichever
pane the user has focused and may not be yours.

## Decide first

Two independent choices, both usually stated in the request:

| Choice | Values | Default when unstated |
| --- | --- | --- |
| Split direction | `right` (side by side) / `down` (stacked) | `right` |
| Model | hosted alias (`sonnet`, `opus`, `haiku`), explicit id, or a local server | hosted, session default |

"Split down and do X with sonnet" fixes both. "Use the local LLM to do X" fixes only the model —
pick `right` and say which you chose.

`herdr` deliberately says `right`/`down` instead of horizontal/vertical, because the two words are
used in opposite senses by tmux and by editors. If the user says horizontal or vertical, confirm
which pane arrangement they mean rather than guessing.

## Spawn a pane

The bundled script wraps split + launch + first prompt:

```bash
SPAWN="$HOME/.agents/skills/herdr-agent-panes/scripts/herdr-agent-pane.sh"

# Hosted model, side by side
"$SPAWN" --name reviewer --direction right --model sonnet \
  --prompt "Review the working-tree diff for correctness bugs."

# Local Anthropic-compatible server, stacked below; model id auto-detected from the server
"$SPAWN" --name local-worker --direction down --base-url http://localhost:8081 \
  --prompt "List the open tasks in this project."
```

It prints the pane id, agent name, resolved model, and the session id.

The plain commands, when the script is unavailable or the case is unusual:

```bash
herdr pane split "$HERDR_PANE_ID" --direction down --cwd "$PWD" --no-focus
herdr agent start <name> --kind claude --pane <pane-id> -- --model sonnet
herdr agent prompt <name> "<task>"
```

Notes that matter:

- `herdr agent start` requires the pane to be sitting at an interactive shell prompt, and returns
  only once the agent is detected and ready. Everything after `--` is passed to `claude`.
- Use `--no-focus` on the split so the user's focus stays where it was.
- Environment must be set on the **split**, via repeated `--env KEY=VALUE`. The launched shell
  inherits it; there is no way to inject it afterwards.
- Agent names are the handle for every later command. Choose something descriptive and unique.

## Targeting a local model

A local server is reached by pointing Claude Code's Anthropic client at it. The server must speak
the Anthropic Messages API — check before launching, because an OpenAI-only endpoint will fail at
the first turn rather than at startup:

```bash
curl -s "$BASE_URL/v1/models" | jq -r '.data[].id'          # exact model id
curl -s -o /dev/null -w '%{http_code}\n' -X POST "$BASE_URL/v1/messages" \
  -H 'content-type: application/json' \
  -d '{"model":"'"$MODEL"'","max_tokens":8,"messages":[{"role":"user","content":"hi"}]}'
```

Read the model id off `/v1/models` rather than retyping it from a launch command or a filename.
Served ids carry a quantization suffix and are easy to get subtly wrong.

The env block the script sets:

```text
ANTHROPIC_BASE_URL=<server>
ANTHROPIC_AUTH_TOKEN=<any non-empty string; local servers ignore it>
ANTHROPIC_MODEL=<id>
ANTHROPIC_DEFAULT_OPUS_MODEL=<id>
ANTHROPIC_DEFAULT_SONNET_MODEL=<id>
ANTHROPIC_DEFAULT_HAIKU_MODEL=<id>
ANTHROPIC_SMALL_FAST_MODEL=<id>
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1
```

Set every alias, not just `ANTHROPIC_MODEL`. Background work — subagents, summarization, the small
fast path — resolves through the tier aliases, and any left unset will try to reach a hosted model
that the local endpoint does not serve.

## Drive and collect

```bash
herdr agent list                                  # names, states, panes
herdr agent prompt <name> "<text>" [--wait]
herdr agent wait <name> --until idle --timeout 240000
herdr agent read <name>                           # terminal output; tail it
herdr agent focus <name>
herdr pane close <pane-id>
```

`herdr agent read` returns raw terminal text including the child's reasoning trace. That trace is
useful evidence — it shows whether the child actually ran a command or only narrated running one.

Before reading, confirm the pane still exists (`herdr pane get <pane-id>`); a closed pane answers
`agent_not_found` / `pane_not_found`. Its output is then unrecoverable, so collect results as each
child finishes rather than batching the reads until the end.

Leave delegated panes open unless the user asked for cleanup — closing one discards its context.

## Verify before relaying

**A delegated agent's output is a claim, not a result.** Check it against the source before
repeating it to the user or building on it. This is not optional for local models, which routinely
narrate a tool call in their reasoning and then print invented output as if the call had returned —
plausible identifiers, plausible file paths, plausible counts, all fabricated. A confident answer
and a hallucinated one look identical in the pane.

Verification is cheap and specific:

- The child reported a list of records, ids, or files → run the query yourself.
- The child reported code changes → read `git diff`, not its summary of the diff.
- The child reported tests pass → run the tests.

For "have the local model do X, then review its work", the review is the parent's job against the
artifacts, and the child's own account of what it did carries no weight.

When a delegated answer turns out to be wrong, say so plainly, give the verified answer, and name
which part was fabricated. Silently substituting your own correct answer hides a real property of
the model the user is evaluating.

## Layout

```bash
herdr pane list                     # ids, tabs, workspaces
herdr pane layout                   # split geometry
herdr pane resize <pane-id> ...
herdr pane zoom <pane-id>           # temporarily fill the tab
```

Repeated splits of the same pane subdivide it, so panes get small quickly. Past two or three
children, split a sibling pane instead, or zoom the one being read.
