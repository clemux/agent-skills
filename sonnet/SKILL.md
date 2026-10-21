---
name: sonnet
description: Run the user's prompt in a Sonnet subagent instead of the main agent. Use when the user invokes /sonnet.
---

# /sonnet — Delegate to Sonnet subagent

The user has invoked `/sonnet`. Take everything after `/sonnet` as the user's prompt and delegate it to a Sonnet subagent.

## Instructions

1. Extract the user's prompt (everything after `/sonnet` in the arguments).
2. Use the **Task** tool to launch a `general-purpose` subagent with `model: "sonnet"`.
3. Pass the user's prompt **verbatim** as the task `prompt`. Do not modify, summarize, or reinterpret it. If the prompt references prior conversation context, include relevant context so the subagent can act on it.
4. When the subagent returns, relay its result back to the user **without modification**.
