# haiku

Runs the user's prompt in a Claude Code subagent on the Haiku model instead of in the main agent.
Invoked as `/haiku <prompt>`.

## Workflow

1. Take everything after `/haiku` as the prompt.
2. Launch a `general-purpose` subagent with `model: "haiku"`.
3. Pass the prompt verbatim, adding prior conversation context only when the prompt refers to it.
4. Relay the subagent's result unchanged.

## Limitations

- Specific to Claude Code's subagent tool and its `haiku` model alias.

See also [sonnet](sonnet.md).
