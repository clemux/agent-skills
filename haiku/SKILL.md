---
name: haiku
description: Run the user's prompt in a Haiku subagent instead of the main agent. Use when the user invokes /haiku.
---

# /haiku — Delegate to Haiku subagent

The user has invoked `/haiku`. Take everything after `/haiku` as the user's prompt and delegate it to a Haiku subagent.

## Instructions

1. Extract the user's prompt (everything after `/haiku` in the arguments).
2. Use the **Task** tool to launch a `general-purpose` subagent with `model: "haiku"`.
3. Pass the user's prompt **verbatim** as the task `prompt`. Do not modify, summarize, or reinterpret it. If the prompt references prior conversation context, include relevant context so the subagent can act on it.
4. When the subagent returns, relay its result back to the user **without modification**.
