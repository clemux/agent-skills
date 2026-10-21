---
name: worktree-compat
description: >
  This skill should be used when the user asks to "set up worktree compatibility",
  "fix worktree issues", "worktree not working", "configure worktrees",
  "mise trust in worktree", "pyrefly worktree", "direnv worktree",
  "WorktreeCreate hook", "worktree .env missing",
  or mentions tools failing in Claude Code worktrees.
---

# Worktree Compatibility

Diagnose and fix tools that break when running in Claude Code worktrees
(`.claude/worktrees/<id>/`). Worktrees are isolated git checkouts used by
subagents — tools often fail because of trust requirements, dotfile-path
exclusions, or missing local config files.

## Diagnostic Procedure

Scan the project for each issue below. Report which apply and suggest fixes.

### 1. mise trust

**Detect:** Check for `mise.toml` or `.mise.toml` at the project root.

**Problem:** mise requires explicit trust for each config file location. Worktrees
get a fresh path, so `mise run` commands fail with a trust error.

**Fix:** Add a `WorktreeCreate` hook that runs `mise trust` after creating the
worktree. See the hook template in `references/worktree-hook-template.sh`.

### 2. pyrefly default excludes

**Detect:** Check `pyproject.toml` for a `[tool.pyrefly]` section, or check for
`pyrefly.toml`.

**Problem:** pyrefly's built-in default exclude pattern `**/.[!/.]*/**` matches
`.claude/` in the worktree's absolute path, causing it to exclude every source
file. The error looks like: "No files found for type checking. All files matched
exclusion patterns."

**Fix:** Add `disable-project-excludes-heuristics = true` to the pyrefly config.
The project should already define its own explicit `project-excludes` entries
(e.g. `__pycache__`, `.venv`). Example:

```toml
[tool.pyrefly]
project-includes = ["**/*"]
project-excludes = [
    "**/__pycache__",
    ".venv",
]
search-path = ["."]
disable-project-excludes-heuristics = true
```

### 3. direnv allow

**Detect:** Check for `.envrc` at the project root.

**Problem:** direnv requires explicit `direnv allow` for each directory. Worktrees
get a fresh path, so environment variables from `.envrc` are not loaded.

**Fix:** Add `direnv allow` to the `WorktreeCreate` hook script, after the
worktree is created. See the hook template in `references/worktree-hook-template.sh`.

### 4. Gitignored config files (.env, etc.)

**Detect:** Check for files that are gitignored but needed at runtime: `.env`,
`.env.local`, local config files.

**Problem:** Worktrees are clean git checkouts. Gitignored files like `.env` are
not present, causing runtime failures (missing API keys, database URLs, etc.).

**Fix — with custom WorktreeCreate hook:** Copy the files in the hook script.
See the template in `references/worktree-hook-template.sh`.

**Fix — without custom hook:** Create a `.worktreeinclude` file at the project
root listing gitignored files to copy into worktrees. `.worktreeinclude` is only
processed by the default worktree creation behavior — it is ignored when a custom
`WorktreeCreate` hook is configured.

## WorktreeCreate Hook Setup

The `WorktreeCreate` hook **replaces** the default git worktree creation entirely.
The hook must:

1. Create the worktree (e.g. `git worktree add`)
2. Run any post-creation steps (mise trust, direnv allow, file copies)
3. Print the absolute worktree path to stdout (this is how Claude Code knows where it is)
4. Redirect all other output to stderr

Add the hook to `.claude/settings.json` (project-level, checked into git):

```json
{
  "hooks": {
    "WorktreeCreate": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "bash .claude/create-worktree.sh"
          }
        ]
      }
    ]
  }
}
```

The hook script template is at `references/worktree-hook-template.sh`. Copy it to
`.claude/create-worktree.sh`, uncomment the sections relevant to the project, and
make it executable.

## Diagnostic Output Format

After scanning, produce a summary like:

```
Worktree compatibility scan:
  [x] mise.toml found — WorktreeCreate hook needed for `mise trust`
  [ ] pyrefly — not used in this project
  [x] .envrc found — WorktreeCreate hook needed for `direnv allow`
  [ ] .env — no gitignored config files detected

Suggested fixes:
  1. Create .claude/create-worktree.sh (see template)
  2. Add WorktreeCreate hook to .claude/settings.json
```

## Additional Resources

- **`references/worktree-hook-template.sh`** — Template hook script with
  commented sections for mise, direnv, and file copying
