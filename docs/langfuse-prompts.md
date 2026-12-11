# langfuse-prompts

`langfuse-prompts` reads a prompt kept in [Langfuse](https://langfuse.com) and publishes a new
version of it with the `langfuse` CLI.

## Installation

The portable default mapping is:

```text
langfuse-prompts        claude codex agents
```

Run `./install.sh` to link the skill into its configured harness roots. It needs the `langfuse`
CLI and `jq`.

## Settings

The CLI loads no settings file by itself. The skill passes
`${XDG_CONFIG_HOME:-~/.config}/langfuse/cli.env` as `--env` when that file exists; otherwise the CLI
reads `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` and `LANGFUSE_BASE_URL` from the environment.

## Workflow

Reading:

```bash
langfuse --env <file> api prompts list
langfuse --env <file> api prompts get <name>                 # the production version
langfuse --env <file> api prompts get <name> --label latest  # the newest version
langfuse --env <file> api prompts get <name> --version <n>
```

Publishing a version:

1. The agent reads the current version into a file and writes the new text to another.
2. It creates the version with the `production` label, which `get` and applications return by
   default, keeping the type, config and tags, with a commit message:

   ```bash
   jq --rawfile prompt <new text file> --arg msg '<commit message>' \
     '{type, name, prompt: $prompt, config, tags, labels: ["production"], commitMessage: $msg}' \
     <current version file> |
     langfuse --env <file> api prompts create --body-file -
   ```

3. It reads the prompt back and checks its version, its labels and its text.

A prompt the user writes and edits themselves changes only on the user's own word, not on another
agent's request.

Publishing moves `production` off the previous version. `api prompts update-version <name>
<version> --body-json '{"newLabels":["production"]}'` puts it back on an earlier one.

## Limitations

- A `chat` prompt's text is a list of messages, which the agent builds as JSON; the `jq` command
  above covers `text` prompts.
- `--curl` and the settings file hold the keys; the skill does not print them.
