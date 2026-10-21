# worktree-compat

Diagnoses and fixes project tooling that breaks inside Claude Code worktrees
(`.claude/worktrees/<id>/`).

## Checks

| Detected | Problem in a worktree | Fix |
| --- | --- | --- |
| `mise.toml` / `.mise.toml` | The new path is not trusted | `mise trust` in a `WorktreeCreate` hook |
| pyrefly config | The default exclude `**/.[!/.]*/**` matches `.claude/` in the path, so every file is excluded | `disable-project-excludes-heuristics = true` with explicit `project-excludes` |
| `.envrc` | The new directory is not allowed | `direnv allow` in a `WorktreeCreate` hook |
| Gitignored runtime files (`.env`, …) | Absent from a clean checkout | Copy them in the hook, or list them in `.worktreeinclude` when no custom hook is set |

The skill reports which checks apply and the suggested fixes.

## Hook template

[`references/worktree-hook-template.sh`](../worktree-compat/references/worktree-hook-template.sh)
is a `WorktreeCreate` hook script with commented sections for mise, direnv, and file copies. A
custom `WorktreeCreate` hook replaces the default worktree creation: it creates the worktree,
runs the setup, and prints only the absolute worktree path on stdout. `.worktreeinclude` is
ignored once such a hook is configured.

## Limitations

- Specific to Claude Code worktrees and its `WorktreeCreate` hook.
- Covers mise, pyrefly, direnv, and gitignored files only.
