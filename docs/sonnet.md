# sonnet

Runs the user's prompt in a Claude Code subagent on the Sonnet model instead of in the main agent.
Invoked as `/sonnet <prompt>`.

## Workflow

1. Take everything after `/sonnet` as the prompt.
2. Launch a `general-purpose` subagent with `model: "sonnet"`.
3. Pass the prompt verbatim, adding prior conversation context only when the prompt refers to it.
4. Relay the subagent's result unchanged.

## Limitations

- Specific to Claude Code's subagent tool and its `sonnet` model alias.

See also [haiku](haiku.md).
