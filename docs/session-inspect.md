# session-inspect

`session-inspect` is a compact, read-only frontend for exact local AgentsView
session analysis. It supports Claude, Codex, and OMP sessions through one
normalized interface. The active runtime does not parse native transcripts.

## Installation

The portable default mapping is:

```text
session-inspect         claude codex agents
```

Run `./install.sh` to link the skill into its configured harness roots.
AgentsView must also be installed and have access to the local session archive.

## Commands

```bash
INSPECT="$HOME/.agents/skills/session-inspect/scripts/session_inspect.py"
python3 "$INSPECT" inspect <exact-session-id>
python3 "$INSPECT" inspect <exact-session-id> --verbose
python3 "$INSPECT" inspect <exact-session-id> --json
python3 "$INSPECT" diff <exact-session-a> <exact-session-b>
```

Targets are exact AgentsView session IDs, not transcript paths. Exact lookup
and local refresh use the same runtime for recent and archived Claude, Codex,
and OMP sessions.

## Normalized output

Compact human output contains:

- observation and refresh state;
- direct, child, and inclusive token totals;
- direct input, cache-read, cache-write, and output usage;
- typed human-turn, assistant-message, tool-call, normalized-record, and
  child-message counts;
- warnings only for disagreement, fallback, or degraded data.

`--verbose` adds project, machine, working directory, health, quality, detailed
relationships, observation timestamps, effective privacy mode, and per-model
usage. `--json` exposes the normalized structure. Every normalized field carries
its value, availability, source, method, and capability state; unsupported
fields are explicit rather than estimated.

Direct usage and cost are summed from AgentsView per-message breakdown rows.
Stored headline output is used only for a consistency check. A mismatch emits a
warning and does not replace the summed result.

Child and inclusive usage use AgentsView's combined contract when capability
detection finds it. A newer CLI is queried directly. If the CLI lacks the
surface, the wrapper may probe the loopback REST endpoint. If AgentsView does
not supply a combined breakdown, child and inclusive fields remain unavailable.

The output never treats `ended_at` as proof that a session is final. It reports
`possibly-live` unless AgentsView provides an explicit finality field, and it
keeps the refresh attempt, activity timestamp, and index-timestamp availability
separate.

## Privacy and writes

The wrapper performs one exact-session local refresh before inspection. Every
AgentsView subprocess receives:

```text
AGENTSVIEW_TELEMETRY_ENABLED=0
AGENTSVIEW_DISABLE_UPDATE_CHECK=1
```

It does not invoke bare multi-host sync, remote servers, external insights,
publishing, PostgreSQL push, or DuckDB push. The only fallback transport is the
loopback AgentsView REST endpoint. Session transcripts are never modified.

## Comparison

`diff` subtracts the left normalized AgentsView usage from the right normalized
usage for direct, child, and inclusive scopes. It does not compare transcript
text, command catalogs, read paths, skills, or parser diagnostics.

## Files

- [`scripts/agentsview_runtime.py`](../session-inspect/scripts/agentsview_runtime.py)
  — active AgentsView client, normalization, rendering, and comparison runtime.
- [`scripts/session_inspect.py`](../session-inspect/scripts/session_inspect.py)
  — executable entry point plus dormant historical native parser source.
- [`tests/test_session_inspect.py`](../session-inspect/tests/test_session_inspect.py)
  — active AgentsView wrapper contract tests.
- `tests/historical_native_parser_test.py` — dormant historical native-parser
  coverage; it is intentionally outside the active `test_*.py` discovery set.
- [`references/formats.md`](../session-inspect/references/formats.md) — historical
  native-parser format notes.
