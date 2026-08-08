# Verified CLI commands, quoting, and environment detail

Read this before composing `obsidian` CLI mutations or content-heavy `create`
commands. SKILL.md holds the access ladder, targeting, sandbox rule, and
preflight; this file is the command-level detail.

## Verified commands

Keep `vault=clemux-personal` before the command in automation.

| Task        | Command                                               |
| ----------- | ----------------------------------------------------- |
| Create note | `obsidian vault=clemux-personal create path="Folder/Note.md" content="..."` |
| Read note   | `obsidian vault=clemux-personal read file="Note"`     |
| List folder | `obsidian vault=clemux-personal files folder="Folder"` |
| Delete note | `obsidian vault=clemux-personal delete file="Note"`   |
| Rename note | `obsidian vault=clemux-personal rename path="Folder/Note.md" name="New name"` |
| Move note   | `obsidian vault=clemux-personal move path="Folder/Note.md" to="Other folder"` |
| Vault path  | `obsidian vault=clemux-personal vault info=path`       |
| Set property | `obsidian vault=clemux-personal property:set name=id value="NOTE-123" type=text path="Folder/Note.md"` |
| List frontmatter | `obsidian vault=clemux-personal properties path="Folder/Note.md" format=yaml` |

Notes on these:

- Per the access ladder, ordinary reads and listings use harness tools; the `read`
  and `files` rows are for read-back verification after CLI writes.
- `create path=` auto-creates missing folders — there is no separate "make folder"
  command. Use `\n` for newlines inside a double-quoted `content=`. Omit `open` to
  avoid opening the new note. Add `overwrite` only when you deliberately mean to
  replace an existing file (otherwise it errors, which is the safe default).
- `delete` moves the note to Obsidian's trash (recoverable). Add `permanent` only
  when you truly want it gone.
- `property:set` writes only frontmatter (body untouched) and **overwrites** the
  named property. For a list, use `type=list value="A,B"` — commas split into
  items. It may reflow an inline `tags: [...]` into block form (cosmetic; parses
  the same).
- `move to=` takes a destination folder or full path; the destination folder must
  already exist (`move` does not auto-create it).
- To target a different vault, replace `vault=clemux-personal`; the vault
  parameter must stay before the command.

## Shell quoting for content-heavy values

Content with code fences, quotes, or frontmatter mangles easily because the shell
command-substitutes backticks inside double quotes. Wrap the whole `content=`
value in **single quotes** and avoid apostrophes in the text — backticks and inner
`"double quotes"` then stay literal, and real newlines inside the single-quoted
string work fine (no `\n` needed). Then `read` the note back to confirm it
round-tripped.

## Sandbox detail

Verified failure mode: `oaw project create` returns `[Errno 30] Read-only file
system` on the vault path under the Bash sandbox, and the same command succeeds
with the sandbox disabled. Reads need no override.

Harness Write/Edit on vault paths goes through the permission gate rather than
the Bash sandbox; its behavior here is untested. A project may lift the sandbox
restriction by listing vault subtrees in `permissions.additionalDirectories` in
its `.claude/settings.local.json` (honored only in a trusted workspace). Whether
that key extends the sandbox's *write* binds or only the permission-prompt scope
is unconfirmed — check the sandbox block in the session's system prompt for the
vault paths before relying on it.

## Plugins

Don't hand-maintain a plugin list — read the live one from vault config:

- **Enabled community plugins:** `<vault>/.obsidian/community-plugins.json` — a
  JSON array of plugin IDs.
- **Core plugins:** `<vault>/.obsidian/core-plugins.json` — a map of `id: bool`.

Check the files rather than assuming, but as of 2026-07-07: `dataview`
(community) and `bases` (core) enabled, so Dataview blocks and `.base` files
render; `obsidian-kanban` enabled, so `kanban-plugin: board` notes render as
boards. Mermaid renders natively — no plugin needed.

## Compatibility observations

Dated evidence, not timeless behavior — re-verify after Obsidian upgrades.

Observed 2026-08-08 on Obsidian 1.13.4 (installer 1.13.4):

- `vault=clemux-personal vault info=path` returns the absolute vault path
  directly — no `eval` needed.
- `base:query path="Agents/Agent feedback.base" view="Feedback triage"
  format=json` returns rows headlessly.
- `base:views` still acts on the active Base only — help lists no file/path
  parameter — so use a known view name for automation.
- `create` help lists no `silent` flag (omit `open` instead); `overwrite`,
  `rename`, `move`, `delete`, `property:set` present with the parameters used in
  the table above.
- `eval` still rejects top-level `await`; the async-IIFE pattern in
  `references/eval.md` works.

Observed on 1.12.7 (2026-07, not re-checked since): independent read-only calls
may run concurrently after the first successful call; an `eval` error can leave
the shell exit status 0.
