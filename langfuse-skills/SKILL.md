---
name: langfuse-skills
description: Reload the skills kept in Langfuse into the running session, so that it follows their latest published version. Use when the user invokes /langfuse-skills, or asks to update, refresh or reload instructions or skills that come from Langfuse.
---

# Reload skills kept in Langfuse

A skill kept in Langfuse reaches a session as a copy on disk: the session invoked it, or a hook gave
it the text when it started. A version published since then is not in the session. This fetches the
latest copies and has you read yours again.

1. Run `scripts/refresh.sh`, the script beside this file, alone in its command. Pass the skill names
   the user gave; with none, it refreshes the skills it has installed before, which it keeps in a
   record. If it says that none is recorded, ask the user which skills to reload and run it again
   with their names.

   ```bash
   <this skill's directory>/scripts/refresh.sh [name ...]
   ```

   It reaches the Langfuse server and writes into the skills directory. Where your harness
   sandboxes commands, run it with host access through the harness's normal approval flow.

2. It lists each skill with its version, its file and its description. Read the file of every
   listed skill you were given earlier in this session, and of no other: one you invoked, or one
   whose text came at the start (recognise it by its description and its wording). What you read
   replaces the earlier text of that skill.

3. Tell the user which skills you reloaded and their versions, what changes in what you follow, in
   a line each, and any skill the script could not refresh: for that one, the file is the copy
   fetched earlier.

## Settings

`scripts/refresh.sh --help` gives the options and the environment variables: the file of Langfuse
settings, the skills directory (default `~/.claude/skills`) and the label (default `latest`). For
one skill, the script runs:

```bash
langfuse [--env <file>] skills install <name> --label latest --directory ~/.claude/skills --force --no-lockfile
```

The script replaces a skill's folder only when the skill is named or recorded as installed from
Langfuse, and never a folder that is a symbolic link, which belongs to another source.
