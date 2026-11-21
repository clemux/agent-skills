# openspec-review

`openspec-review` is an approval gate for OpenSpec changes: before implementing a change, the
agent opens its `proposal.md` and `design.md` for the user to read, and waits for the user to
approve them or request changes.

## Installation

The portable default mapping is:

```text
openspec-review         claude codex agents
```

Run `./install.sh` to link the skill into its configured harness roots. `SKILL.md` calls the
script through the neutral root, `~/.agents/skills/openspec-review/scripts/review-pane`, so the
`agents` root is required. The script needs Python 3, the `openspec` CLI for validation, and an
agent running in a [bkpr](https://github.com/calops/bkpr) pane with `BKPR_PANE_ID`
and `BKPR_SOCKET` set.

## Opening a review

```bash
~/.agents/skills/openspec-review/scripts/review-pane open <change-dir>   # prints the review ID
```

`open` shows the change in the first viewer found among `mdfried`, `glow` and `less`
(`OPENSPEC_REVIEW_VIEWER` overrides it):

- When `kitty` and a display are available, the review opens in a new kitty window, with the ID
  `kitty:<pid>`. Under niri, the script finds the bkpr client attached to the agent's session
  (the `bkpr` process connected to `$BKPR_SOCKET`), and moves the kitty window to the workspace
  of the niri window containing that client, without taking focus. If that fails, it prints a
  note on stderr and the window stays where it opened.
- Otherwise, or with `--pane`, it splits the agent's bkpr pane, and the ID is the new pane's.

After the viewer quits, the review offers approve, request changes, reread, or close without
deciding. The helper checks the originating pane and its current managed conversation
before queuing the decision and Enter. The helper dismisses the review after bkpr
accepts both inputs. If delivery fails or is uncertain, the review displays the
decision so the user can check the originating chat and send it there if needed.
A delivered prompt starts with `[openspec-review]` and counts as the user's answer.

If the user answers in chat, they can dismiss the open review by quitting the viewer
and choosing `x`. Use the close command only when the user asks the agent to dismiss it.

```bash
~/.agents/skills/openspec-review/scripts/review-pane close <review-id>
```

## Sandboxing

The script talks to the bkpr socket, and under niri to the niri socket and `ss`. A sandbox that
blocks them makes `open` fail, or skip the workspace placement; `SKILL.md` tells the agent to
rerun it outside the sandbox.
