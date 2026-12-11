# langfuse-skills

`langfuse-skills` reloads skills kept in [Langfuse](https://langfuse.com) into a running session.
A session holds the copy of such a skill that was on disk when it invoked it, or the text a hook
gave it at its start; a version published later is not in it. Invoked as `/langfuse-skills`, with
or without skill names.

## Installation

The portable default mapping is:

```text
langfuse-skills         claude codex agents
```

Run `./install.sh` to link the skill into its configured harness roots. It needs the `langfuse`
CLI and `jq`.

## Workflow

1. The agent runs `scripts/refresh.sh` with the names the user gave. With no name, the script
   refreshes the skills it installed before; when it has installed none, the agent asks the user
   for the names.
2. The script lists each skill with its version, its file and its description.
3. The agent reads again the file of each listed skill it was given earlier in the session, and of
   no other, and follows that text from then on.
4. The agent tells the user which skills it reloaded, their versions, what changes, and any skill
   that could not be refreshed.

## The script

```text
refresh.sh [--directory <dir>] [--label <label>] [name ...]
```

For one skill it runs:

```bash
langfuse [--env <file>] skills install <name> --label latest --directory ~/.claude/skills --force --no-lockfile
```

| Setting | What it is | Default |
| --- | --- | --- |
| `LANGFUSE_SKILLS_ENV` | a file of Langfuse settings, passed as `--env` | `${XDG_CONFIG_HOME:-~/.config}/langfuse-skills/env` when it exists; otherwise the CLI's own environment variables |
| `LANGFUSE_SKILLS_DIR`, `--directory` | the skills directory | `~/.claude/skills` |
| `LANGFUSE_SKILLS_LABEL`, `--label` | the label to install | `latest` |

A skill installed by name is recorded in `.langfuse-skills`, a list of names in the skills
directory. With no name, only recorded skills are refreshed: publishing a skill to Langfuse under
the name of a local folder does not replace that folder.

A skill that cannot be fetched is listed with the reason and its copy on disk stays as it was; the
script then exits with status 1.

## Limitations

- A folder of the skills directory that is a symbolic link is never replaced, so a skill linked
  from another source cannot also be refreshed from Langfuse there.
- The script reaches the Langfuse server and writes into the skills directory: a sandboxed harness
  has to run it with host access.
- Publishing a skill to Langfuse is not covered.
