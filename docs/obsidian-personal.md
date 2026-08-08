# obsidian-personal

> temporary adapter skill because
> [kepano/obsidian-skills](https://github.com/kepano/obsidian-skills) were not
> enough. I'm hoping to retire this skill in favor or my (possibly
> over-engineered) obsidian agentic workflow project
> ([clemux/obsidian-agent-workflow](https://github.com/clemux/obsidian-agent-workflow))
>
> Contain hard-coded paths and such, so it doesn't make sense to try and use is
> as is (like the majority of the skills in this repo).

## What it adds over `kepano/obsidian-skills`

- A per-operation access ladder: harness file tools for ordinary Markdown reads
  and edits, the CLI for application semantics (deletes, renames and moves, typed
  properties, Base queries, templates), and `eval` only as a last resort.
- Explicit vault targeting and vault-relative paths for automation.
- A narrow preflight: targeting is verified before the first CLI write; version
  checks only for compatibility-sensitive work. One bounded retry on app
  startup, parallel reads, serialized writes.
- A slim always-loaded `SKILL.md`; the verified command table, shell-quoting
  rules, and the async-eval recipe live in `references/` and load on demand.
- Template discovery before creating structured notes.
- Checks of live plugin state before using optional features.
- Shell-safe writes with read-back verification.
- Documentation of headless Base query limitations.
