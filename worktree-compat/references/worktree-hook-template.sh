#!/usr/bin/env bash
# Claude Code WorktreeCreate hook template.
#
# This hook REPLACES the default git worktree creation. It must:
#   1. Create the worktree
#   2. Run post-creation setup
#   3. Print the absolute worktree path to stdout (nothing else on stdout)
#
# Input (stdin JSON): { "name": "some-slug", "cwd": "/path/to/repo", ... }
# Output (stdout):    absolute path to the created worktree directory
#
# Usage:
#   1. Copy this file to .claude/create-worktree.sh in the project
#   2. Uncomment the sections relevant to the project
#   3. chmod +x .claude/create-worktree.sh
#   4. Add the WorktreeCreate hook to .claude/settings.json

set -euo pipefail

# Read hook input from stdin (JSON piped by Claude Code)
NAME=$(jq -r '.name')
REPO_ROOT=$(git rev-parse --show-toplevel)
DIR="$REPO_ROOT/.claude/worktrees/$NAME"

# --- Create the git worktree (all output to stderr) ---
git worktree add --detach "$DIR" HEAD >&2

# --- mise trust (uncomment if project uses mise.toml) ---
# mise trust --quiet -C "$DIR" >&2

# --- direnv allow (uncomment if project uses .envrc) ---
# (cd "$DIR" && direnv allow) >&2

# --- Copy gitignored config files (uncomment and edit as needed) ---
# cp "$REPO_ROOT/.env" "$DIR/.env" 2>/dev/null || true
# cp "$REPO_ROOT/.env.local" "$DIR/.env.local" 2>/dev/null || true

# --- Print the worktree path (must be the only stdout output) ---
echo "$DIR"
