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
# Resolve the script from this skill's own directory. The loader prints
# "Base directory for this skill: ..." when the skill is invoked — use that.
SPAWN="<this skill's base directory>/scripts/herdr-agent-pane.sh"
[ -x "$SPAWN" ] || echo "not where expected; re-read the skill's base directory"

# Hosted model, side by side
"$SPAWN" --name reviewer --direction right --model sonnet \
  --pane "$HERDR_PANE_ID" \
  --prompt "Review the working-tree diff for correctness bugs." \
  -- --permission-mode acceptEdits

# Local Anthropic-compatible server, stacked below; model id auto-detected from the server
"$SPAWN" --name local-worker --direction down --base-url http://localhost:8081 \
  --prompt "List the open tasks in this project."
```

The model goes in `--model`, which the script reads itself; `--` is only for the remaining `claude`
flags. Passing `-- --model sonnet` also works but leaves the script's own summary line reporting
`<session default>`, so the printed model no longer matches the running one.

`--pane` defaults to `$HERDR_PANE_ID` and is worth passing explicitly anyway. Several agent sessions
share one herdr instance, so an unset or stale variable silently splits somebody else's pane.

It prints the pane id, agent name, resolved model, and the session id. Keep that session id —
it is how the conversation is reached again after the pane is gone.

Never hardcode an absolute path to the script. This skill is deployed through per-skill symlinks
and lives at a different path under each agent runtime; a path that works on one machine silently
fails on the next.

The plain commands, when the script is unavailable or the case is unusual:

```bash
herdr pane split "$HERDR_PANE_ID" --direction down --cwd "$PWD" --no-focus
herdr agent start <name> --kind claude --pane <pane-id> -- --model sonnet
herdr agent prompt <name> "<task>"
```

Notes that matter:

- `herdr agent start` requires the pane to be sitting at an interactive shell prompt, and returns
  only once the agent is detected and ready. Everything after `--` is passed to `claude`.
- Set the child's **permission mode at launch**, because it cannot be changed afterwards:
  `-- --permission-mode acceptEdits` (modes: `acceptEdits`, `auto`, `bypassPermissions`, `manual`,
  `dontAsk`, `plan`). This is the single highest-value decision here. A child left in `manual`
  stops at its first tool call — even a read-only `grep` — and waits for a keypress it will never
  get, which costs a full round of detect-and-unblock described below. `acceptEdits` is the
  dependable choice for a child that reads, runs commands, or edits files.
  `bypassPermissions` is the user's call, not a convenience default. `claude --help` lists the mode
  names without saying what they do, so do not infer `auto` or `dontAsk` from the word — try one in
  a throwaway pane and read what it actually gates before relying on it.
- Use `--no-focus` on the split so the user's focus stays where it was.
- Environment must be set on the **split**, via repeated `--env KEY=VALUE`. The launched shell
  inherits it; there is no way to inject it afterwards.
- Agent names are the handle for every later command. Choose something descriptive and unique.
- The child starts with none of this conversation's context, so name the tool you expect it to use
  and the path to run it in. Left to infer, a child will reach for generic `grep` over a directory
  it guessed at rather than the project's own CLI — often arriving at a right-looking answer by a
  route you would not have accepted.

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
herdr agent list                                  # names, states, panes (JSON; pipe through jq)
herdr agent prompt <name> "<text>" [--wait]
herdr agent wait <name> --timeout 240000          # see below: do not narrow this to --until idle
herdr agent read <name>                           # terminal output; tail it
herdr agent send-keys <name> Enter                # answer a prompt the child is stuck on
herdr agent focus <name>
herdr pane close <pane-id>
```

`herdr agent read` returns raw terminal text including the child's reasoning trace. That trace is
useful evidence — it shows whether the child actually ran a command or only narrated running one.

### A returned `wait` does not mean the turn finished

Bare `herdr agent wait` matches `idle`, `done`, or `blocked`. Narrowing it with `--until idle`
fails in both directions at once. A child that has not started working yet is already `idle`, so the
wait returns immediately on a state left over from before the prompt landed; and a child given a
single task settles in `done` rather than returning to `idle`, so once it really has finished the
wait can never match and burns the whole timeout. Both were observed in the same run.

Do not trust the state even when the wait was right to return. A child sitting on an unanswered
permission dialog has been observed reporting `agent_status: idle` with `interactive_ready: true`.
To a parent that waits and then relays, a half-finished turn is indistinguishable from a complete
one.

So after every wait, tail the read and look at what is actually on screen before treating anything
as an answer:

```bash
herdr agent wait <name> --timeout 240000 >/dev/null 2>&1
herdr agent read <name> | tail -80
```

Read a generous window. Claude Code's own footer — input box, status line, hints — occupies the
last dozen or so lines, so a `tail -40` can be entirely chrome and show none of the answer or the
dialog you are looking for.

A pending dialog ends in a numbered choice list and `Do you want to proceed?`. Answer it and wait
again — a stalled child can need this several times in one task:

```bash
herdr agent send-keys <name> Enter    # accept the highlighted option
herdr agent send-keys <name> esc      # cancel it instead
```

Enter takes whichever option is highlighted, so confirm the result with a fresh read rather than
assuming which one that was. If you find yourself in this loop at all, the child's permission mode
was set wrong at launch; fix that next time rather than babysitting the pane.

### Closing a pane does not destroy the conversation

Closing discards the live pane and its scrollback — not the child's context. The transcript is
already on disk at `~/.claude/projects/<cwd-with-slashes-as-dashes>/<session-id>.jsonl` and stays
there, so a closed session resumes with `claude --resume <session-id>` from the same directory.
This is why the session id the spawn script prints is worth recording: it, not the pane, is the
durable handle.

What that changes in practice: read a child's results while its pane is live (scrollback is finite
and the user may close or reuse the pane), but do not tell the user that closing a pane loses their
work, and do not keep panes open out of a fear of losing context. Still, leave them open unless the
user asked for cleanup — reopening costs a resume they did not ask for. Before reading, confirm the
pane exists (`herdr pane get <pane-id>`); a closed one answers `agent_not_found` / `pane_not_found`.

## Verify before relaying

**A delegated agent's output is a claim, not a result.** Check it against the source before
repeating it to the user or building on it. This is not optional for local models, which routinely
narrate a tool call in their reasoning and then print invented output as if the call had returned —
plausible identifiers, plausible file paths, plausible counts, all fabricated. A confident answer
and a hallucinated one look identical in the pane.

Hosted children fail more quietly: the output is often correct but partial (the turn was still
blocked when you read it) or reached by a route you would have rejected. Checking the claim against
the source catches both, so check regardless of which model is in the pane.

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

Closing a tab's last pane closes the tab with it, so a tidy-up that closes the panes and then calls
`herdr tab close` gets `{"error":{"code":"tab_not_found",...}}` and exit status 1 on the tab. Nothing
is wrong — the tab is already gone — but under `set -e` that harmless error aborts the script before
whatever cleanup came after it.

Repeated splits of the same pane subdivide it, so panes get small quickly. Past two or three
children, split a sibling pane instead, or zoom the one being read.
