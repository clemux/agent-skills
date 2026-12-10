# openspec-review

`openspec-review` is an approval gate for OpenSpec changes, in two steps. The agent writes a
change's `proposal.md` and asks the user to approve it; only then does it write `design.md` and
ask again. Nothing is implemented before both are approved, and an edit of an approved file needs a
new approval.

## Installation

The portable default mapping is:

```text
openspec-review         claude codex agents
```

Run `./install.sh` to link the skill into its configured harness roots. It needs the `openspec`
CLI for validation.

## Where the user answers

Without anything else installed, the agent asks in its own conversation, with the paths of the
files to read.

When a command named `openspec-review` is on the `PATH`, the agent uses it to show the change on a
page and to keep the approvals. The skill uses these subcommands, which answer in JSON:

| Command | What it does |
| --- | --- |
| `open <change>` | makes a revision of the step that is due; gives its page, digest and the answers to offer |
| `confirm <change> …` | records that a verdict is the user's own, and how that is known |
| `verdict <change>` | reads the verdict, with the reason, notes and questions the user wrote on the page |
| `wait <change>` | returns when the user has decided or asked a question |
| `reply <change> <comment> <text>` | answers a question on the page |
| `resolve <change> <comment> --note <text>` | says on the page how the new revision answers a note |
| `check <change> [--step proposal]` | fails unless the user approved the files as they are now |

An agent in a [bkpr](https://github.com/calops/bkpr) channel asks there, with the answers as
buttons where the channel's reader shows them.
