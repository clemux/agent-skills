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

Supplements the `obsidian:obsidian-cli` plugin skill with facts specific to this
machine plus the command subset already verified here. Read that plugin skill for
full CLI syntax; this file is the machine-specific layer on top of it.

## Vault

- **Name:** `clemux-personal`.
- **Path:** `/home/clemux/Documents/notes/Notes/clemux-personal`
- **CLI:** the registered standalone CLI from the Obsidian 1.12.7+ installer. It is
  not the Electron application entrypoint; never add `--no-sandbox` or other Electron
  flags.
- **Targeting:** the CLI uses the vault containing the current working directory when
  applicable, otherwise the active vault. For automation, always put
  `vault=clemux-personal` before the command so cwd/focus cannot redirect an operation.
- **Working mode:** pick the mechanism per operation — see "Choosing the access
  mechanism" below. Not everything goes through the `obsidian` CLI.
- **Vault-relative paths:** paths passed to the CLI are relative to the vault root.
  Include the complete subfolder path, but do not prefix it with the vault name.

## Choosing the access mechanism

Match the tool to the operation:

1. **Ordinary Markdown reads and source-preserving edits** — use the harness file
   tools (Read, Edit, Grep, Glob) directly on vault files; Obsidian reindexes on
   its own. Avoid writing to a note the user is actively editing with unsaved
   changes.
2. **Application semantics** — use the `obsidian` CLI when the operation's meaning
   lives in Obsidian: `base:query`, typed `property:set`, template rendering,
   plugin state, panes/workspace. Two operations always go through the CLI even
   though they look like plain file operations:
   - **Deletes:** CLI `delete` lands in Obsidian's trash and stays recoverable; a
     direct `rm` does not.
   - **Renames and moves:** CLI `rename` and `move` rewrite wikilink backlinks so
     links stay resolved; a direct `mv` leaves backlinks stale and the index
     treats it as delete-plus-create. Never `mv` a vault note directly.
3. **`obsidian eval`** — last resort, gated on the cost of the alternative: use it
   only when it collapses many tool calls or file reads into one small result
   (index-backed answers such as `metadataCache` backlinks, cross-note
   aggregations) or when no other interface can produce the answer at all. Never
   use it when a single harness call yields the same answer. Eval's savings are
   partly spent writing and debugging the JavaScript, so the payoff must be
   obvious, not speculative.

For frontmatter on ordinary notes, prefer `property:set` for typed or list
properties; harness Edit is fine for trivial string tweaks. New structured notes
stay template-first through the CLI (see "Template-first note creation"); harness
Write is the fallback, not the default.

## Sandbox and vault writes

The vault lives outside the Bash sandbox's write allowlist, which covers the project
working directory and `$TMPDIR` and nothing else by default. **Reads work sandboxed;
writes do not.** Verified failure mode: `oaw project create` returns
`[Errno 30] Read-only file system` on the vault path, and the same command succeeds
with the sandbox disabled.

So for any Bash-invoked vault write — `oaw` lifecycle commands, `obsidian` CLI
mutations — pass `dangerouslyDisableSandbox: true` on the first call rather than
discovering the restriction from a failure. The retry costs a round trip, and only
`oaw` writes are transactional: an `obsidian` CLI write denied partway through has
nothing to roll back.

Reads need no override, and a vault write failing with `Read-only file system` or
`Operation not permitted` is this restriction, not a vault, permissions, or Obsidian
problem. (Harness Write/Edit on vault paths goes through the permission gate rather
than the Bash sandbox; its behavior here is untested.)

A project may lift this by listing vault subtrees in `permissions.additionalDirectories`
in its `.claude/settings.local.json` — project-scoped entries are honored only in a
workspace whose trust dialog has been accepted. Whether that key extends the sandbox's
*write* binds or only the permission-prompt scope is unconfirmed, so check the sandbox
block in the session's system prompt for the vault paths before relying on it.

## User-facing note references

When reporting a durable vault note with a stable frontmatter ID, refer to it
primarily as `obs:<ID>`, not by filesystem path or Markdown link. Use a path only
when diagnosing storage or location issues, when the user asks for it, or when the
note has no stable ID.

## Template-first note creation

Before automating creation of a structured Obsidian note, check whether the vault
already has a suitable template and render that template instead of reconstructing
the note structure in an agent prompt or hard-coded prose. Templates conserve agent
tokens, keep structure user-editable, and make output consistent across agents.

Workflow-specific skills should name the exact template and command they use. Only
generate the structure directly when no suitable template exists or when the file is
explicitly machine-owned.

When reporting a captured issue, task, or idea, distinguish recording it in the
vault from implementing it in a code repository. Say "recorded as `obs:<ID>`" for
a vault-only action. Mention repository modification only when code or tracked
repository files were actually changed.

## Plugins

Don't hand-maintain a plugin list — read the live one from the vault config:

- **Enabled community plugins:** `<vault>/.obsidian/community-plugins.json` — a JSON
  array of plugin IDs.
- **Core plugins:** `<vault>/.obsidian/core-plugins.json` — a map of `id: bool`.

What matters when authoring notes (check the files rather than assuming):

- **`dataview`** (community) and **`bases`** (core) were enabled as of 2026-07-07, so
  Dataview query blocks and `.base` files render. **Mermaid renders natively** — no
  plugin needed.
- **`obsidian-kanban`** (community) was enabled as of 2026-07-07, so notes in the
  Kanban board format (`kanban-plugin: board` frontmatter) render as boards.

## Discovering commands

Run plain `obsidian help` (or `obsidian help <command>` for one command's options).
Don't pipe it through `grep`/`head`/etc. — a compound command trips an approval
prompt, while the bare command runs freely. The `help` output is authoritative and
always current, so prefer it over guessing a command exists.

## Connection preflight, retry, and concurrency

Before the first actual `obsidian` CLI call in a session, run:

```bash
obsidian version
obsidian vault=clemux-personal vault info=path
```

The first CLI call launches Obsidian when needed. If the vault preflight fails only
because the app is still starting or the CLI cannot yet connect, wait two seconds and
retry it once. Do not retry syntax, missing-file, permission, or validation errors;
surface those immediately. Do not add Electron flags as a connection workaround.
A session that uses only harness file tools (or the `oaw` CLI) never makes a CLI
call, so it needs no preflight and never launches the app.

Independent read-only calls may run concurrently after preflight (verified on
1.12.7). No write mechanism here is transactional, so — whether writes go
through the CLI or harness tools — serialize operations that touch the same note or
jointly maintain an invariant, and read back shell-sensitive or otherwise
consequential writes.

## Asynchronous eval

For the rare eval that passes the last-resort test in "Choosing the access
mechanism", the mechanics below keep it safe.

Obsidian 1.12.7 evaluates `obsidian eval` code as an ordinary script, not an ES
module, so top-level `await` is rejected. Wrap promise-returning APIs such as
`app.vault.read` and `app.vault.modify` in an async IIFE. Keep the whole `code=`
value single-quoted so the shell leaves JavaScript template literals and inner double
quotes unchanged.

Guard mutations with an exact path and expected state, await related writes in
sequence, and read back consequential changes before reporting success:

```bash
obsidian vault=clemux-personal eval code='(async () => {
  const path = "Folder/Note.md";
  const expected = "status: draft";
  const replacement = "status: ready";
  const file = app.vault.getAbstractFileByPath(path);
  if (!file) throw new Error(`Missing file: ${path}`);
  const before = await app.vault.read(file);
  if (!before.includes(expected)) {
    throw new Error(`Missing expected state: ${expected}`);
  }
  const updated = before.replace(expected, replacement);
  await app.vault.modify(file, updated);
  const after = await app.vault.read(file);
  if (after !== updated) throw new Error("Read-back verification failed");
  return JSON.stringify({ path, verified: true });
})()'
```

The file and expected-state checks occur before `modify`, so either mismatch fails
without writing. On the verified CLI version, an eval error can still leave the shell
command with status 0; require the explicit verified result instead of relying on exit
status alone.

## Workflow routing

- Use `obsidian-capture` for general side observations and reminders.
- Use `oaw feedback create` for agent-tooling friction; load the `oaw` skill for the
  current schema, provenance rules, and command options.
- Use `oaw` for `obs:`-prefixed references.

`base:query path="Agents/Agent feedback.base" view="Feedback triage" format=json`
returns rows headlessly on 1.12.7. `base:views` still acts on the active Base and has
no file/path parameter in current help, so use a known view name for automation.

## Verified commands

Keep `vault=clemux-personal` before the command in automation.

| Task        | Command                                               |
| ----------- | ----------------------------------------------------- |
| Create note | `obsidian vault=clemux-personal create path="Folder/Note.md" content="..."` |
| Read note   | `obsidian vault=clemux-personal read file="Note"`     |
| List folder | `obsidian vault=clemux-personal files folder="Folder"` |
| Delete note | `obsidian vault=clemux-personal delete file="Note"`   |
| Vault path  | `obsidian vault=clemux-personal vault info=path`       |
| Set property | `obsidian vault=clemux-personal property:set name=id value="NOTE-123" type=text path="Folder/Note.md"` |
| List frontmatter | `obsidian vault=clemux-personal properties path="Folder/Note.md" format=yaml` |

Notes on these:

- Per the access ladder, ordinary reads and listings use harness tools; the `read`
  and `files` rows are for read-back verification after CLI writes.
- `create path=` auto-creates any missing folders in the path — there's no separate
  "make folder" command. Use `\n` for newlines inside `content=`. The standalone
  1.12.7 help does not list the old `silent` flag; omit `open` to avoid opening the
  new note. Add `overwrite` only when you deliberately mean to replace an existing
  file (otherwise it errors, which is the safe default).
- **Content-heavy notes** (code fences, quotes, frontmatter) mangle easily because the
  shell command-substitutes backticks inside double quotes. Wrap the whole `content=`
  value in **single quotes** and avoid apostrophes in the text — that makes backticks
  and inner `"double quotes"` literal. Real newlines inside the single-quoted string
  work fine (no need for `\n`). Then `read` it back to confirm it round-tripped.
- `delete` moves the note to Obsidian's trash (recoverable). Add `permanent` only when
  you truly want it gone.
- `vault info=path` returns the absolute path directly — no need for `eval`.
- `property:set` writes only frontmatter (body untouched) and **overwrites** the named
  property. For a list, use `type=list value="NOTE-123,W0"` — commas split into items.
  It may reflow an inline `tags: [...]` into block form (cosmetic; parses the same).
- To target a different vault, replace `vault=clemux-personal`; the vault parameter
  must remain before the command.
