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
agent running in a [bkpr](https://github.com/calops/bkpr) pane (`BKPR_PANE_ID` set).

## Opening a review

```bash
~/.agents/skills/openspec-review/scripts/review-pane open <change-dir>   # prints the review ID
~/.agents/skills/openspec-review/scripts/review-pane close <review-id>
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
deciding. A decision is typed into the agent's pane as a prompt starting with
`[openspec-review]`, which the skill treats as the user's answer.

## Sandboxing

The script talks to the bkpr socket, and under niri to the niri socket and `ss`. A sandbox that
blocks them makes `open` fail, or skip the workspace placement; `SKILL.md` tells the agent to
rerun it outside the sandbox.
