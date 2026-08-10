# herdr-agent-panes

`herdr-agent-panes` delegates work to a second Claude Code instance running in a split
terminal pane, driven from the command line through the `herdr` CLI. The child agent can
run on a hosted Claude model or on a local Anthropic-compatible server.

## Installation

The portable default mapping is:

```text
herdr-agent-panes       claude codex agents
```

Run `./install.sh` to link the skill into its configured harness roots. The skill requires
the `herdr` CLI, a running herdr session, and `jq`; `curl` is needed only for local-server
routing.

## Spawning

```bash
SPAWN="$HOME/.agents/skills/herdr-agent-panes/scripts/herdr-agent-pane.sh"

"$SPAWN" --name reviewer --direction right --model sonnet --prompt "<task>"
"$SPAWN" --name worker --direction down --base-url http://localhost:PORT --prompt "<task>"
```

`--direction` takes `right` (side by side) or `down` (stacked), matching herdr's own
vocabulary; the skill avoids "horizontal" and "vertical", which tmux and editors use in
opposite senses. Without `--base-url` the agent uses hosted models and `--model` accepts the
usual aliases. With `--base-url` the script reads the served model id from `/v1/models`
unless `--model` overrides it, verifies the endpoint answers the Anthropic Messages API, and
sets the `ANTHROPIC_*` environment on the split. The script prints the pane id, agent name,
resolved model, and session id.

The equivalent plain commands are documented in `SKILL.md`, along with the local-model
environment block.

## Races the script handles

Two timing gaps between herdr's readiness signals and the child's actual state:

- `herdr pane split` returns before the new pane's shell reaches its prompt, so
  `herdr agent start` can fail with `agent_pane_busy`. The script retries that specific
  error for up to 20 seconds and closes the orphaned pane on any other failure.
- `herdr agent start` reports the agent ready before its TUI accepts a submission, so a
  prompt sent immediately can land in the input box unsent. The script submits with
  `--wait --until working`, and on a stall sends an Enter keypress, which submits the text
  already typed rather than duplicating it.

## Verifying delegated output

The skill treats a child agent's output as a claim to be checked against the source rather
than a result to relay. Local models in particular will describe a tool call in their
reasoning trace and then print invented output as though the call had returned. Reported
records are re-queried, reported code changes are read from the diff, and reported passing
tests are re-run. For a delegate-then-review request, the review is performed by the parent
against the artifacts, not against the child's account of its own work.

## Collecting results

```bash
herdr agent list
herdr agent wait <name> --until idle --timeout <ms>
herdr agent read <name> [--source recent-unwrapped]
herdr pane close <pane-id>
```

A closed pane answers `agent_not_found` / `pane_not_found` and its output is unrecoverable,
so results are collected as each child finishes rather than batched to the end. Repeated
splits of one pane subdivide it, so beyond two or three children the skill splits a sibling
pane or zooms the pane being read.
