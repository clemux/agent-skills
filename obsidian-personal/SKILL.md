---
name: obsidian-personal
description: >-
  Personal Obsidian vault adapter for this user's environment: vault identity and
  paths, the per-operation access ladder (harness file tools vs. `obsidian` CLI
  vs. eval), standalone CLI targeting/preflight/retry behavior, verified
  commands, plugin-state locations, and routing to OAW and capture workflows.
  Use whenever reading, editing, creating, renaming, moving, or deleting notes
  in the personal vault or running the `obsidian` CLI on this machine — including
  plain Markdown edits with harness tools, so the delete and rename rules apply.
  Complements the generic `obsidian:obsidian-cli` plugin skill.
---

# Personal Obsidian vault

Machine-specific layer over the `obsidian:obsidian-cli` plugin skill. This file
holds the always-needed essentials; command details live in `references/` and are
read only when the operation calls for them.

## Vault

- **Name:** `clemux-personal`
- **Path:** `/home/clemux/Documents/notes/Notes/clemux-personal`
- **CLI:** the registered standalone CLI (Obsidian 1.12.7+ installer; observations
  re-verified on 1.13.4). It is not the Electron entrypoint — never add
  `--no-sandbox` or other Electron flags.
- **Targeting:** in automation, always put `vault=clemux-personal` *before* the
  command so cwd/focus cannot redirect an operation. CLI paths are vault-relative;
  include subfolders but never prefix the vault name.

## Choosing the access mechanism

Match the tool to the operation:

1. **Ordinary Markdown reads and source-preserving edits** — harness file tools
   (Read, Edit, Grep, Glob) directly on vault files; Obsidian reindexes on its
   own. Avoid writing to a note the user is actively editing with unsaved changes.
2. **Application semantics** — the `obsidian` CLI when the operation's meaning
   lives in Obsidian: `base:query`, typed `property:set`, template rendering,
   plugin state, panes/workspace. Two operations always go through the CLI even
   though they look like plain file operations:
   - **Deletes:** CLI `delete` lands in Obsidian's trash and stays recoverable; a
     direct `rm` does not.
   - **Renames and moves:** CLI `rename` and `move` rewrite wikilink backlinks so
     links stay resolved; a direct `mv` leaves backlinks stale. Never `mv` a
     vault note directly.
3. **`obsidian eval`** — last resort: only when it collapses many tool calls into
   one small result (index-backed answers, cross-note aggregations) or nothing
   else can produce the answer. Before writing any eval, read
   `references/eval.md` for the required guard pattern.

For frontmatter, prefer `property:set` for typed or list properties; harness Edit
is fine for trivial string tweaks. New structured notes are template-first: render
an existing vault template through the CLI rather than reconstructing structure
in a prompt (harness Write is the fallback, not the default).

## Sandbox rule for Bash-invoked vault writes

The Bash sandbox permits vault **reads** but not **writes**. For any Bash-invoked
vault write — `oaw` lifecycle commands, `obsidian` CLI mutations — pass
`dangerouslyDisableSandbox: true` on the first call rather than discovering the
restriction from a failure; only `oaw` writes are transactional, so a CLI write
denied partway through has nothing to roll back. `Read-only file system` or
`Operation not permitted` on a vault path is this restriction, not a vault or
permissions problem. Evidence and scope: `references/cli.md`.

## Preflight

No routine preflight. Before the first CLI **write** of a session, verify
targeting with `obsidian vault=clemux-personal vault info=path` (expect the path
above). Run `obsidian version` only for compatibility-sensitive work or after an
observed behavior mismatch. Explicitly targeted read-only CLI calls need no
preflight at all. If the very first CLI call fails only because the app is still
starting, wait two seconds and retry once; surface syntax, missing-file, and
validation errors immediately instead. No write mechanism here is transactional:
serialize operations that touch the same note, and read back consequential writes.

## Command details — read before composing CLI commands

Read `references/cli.md` before composing any CLI mutation or content-heavy
`create` — it holds the verified command table, the shell-quoting rules that keep
backticks and quotes intact, plugin-state file locations, and dated 1.13.4
compatibility observations. Discover anything else with plain `obsidian help`
(or `obsidian help <command>`); don't pipe it through filters — the bare command
runs freely while a compound command trips an approval prompt.

## Conventions and routing

- Refer to durable notes with stable IDs as `obs:<ID>`, not by path — paths only
  for storage diagnosis or when asked. Say "recorded as `obs:<ID>`" for
  vault-only actions; claim repository changes only when tracked files changed.
- Use `obsidian-capture` for side observations, `oaw` for `obs:`-prefixed
  references, and `oaw feedback create` (load the `oaw` skill first) for
  agent-tooling friction.
