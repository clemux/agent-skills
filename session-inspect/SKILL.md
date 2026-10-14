---
name: session-inspect
description: Inspect and compare exact local Claude, Codex, and OMP sessions through AgentsView. Use when an agent needs compact direct, child, inclusive, per-model usage and cost, typed activity counts, observation freshness, session metadata, child lineage, model/effort provenance, or a normalized comparison between coding-agent sessions.
---

# Session Inspect

Use the bundled AgentsView frontend instead of reading raw transcripts:

```bash
INSPECT="$HOME/.agents/skills/session-inspect/scripts/session_inspect.py"
python3 "$INSPECT" inspect <exact-session-id>
python3 "$INSPECT" diff <exact-session-a> <exact-session-b>
```

AgentsView must be installed and its local archive must contain, or be able to
refresh, the requested session. The runtime accepts exact session IDs only.
Claude, Codex, and OMP IDs use the same lookup path, including sessions whose
source transcript has been archived but whose AgentsView index entry remains.

Start with the compact human output. It reports direct, child, and inclusive
usage; input/cache/output breakdowns; typed human, assistant, tool, normalized
record, and child counts; refresh state; and only material warnings. Use
`--verbose` for project, machine, health, quality, observation timestamps,
relationships, effective privacy mode, and per-model usage. Use `--json` for
downstream processing; each normalized field identifies its source, method,
availability, and capability state.

The wrapper refreshes the exact local session before reporting it. It disables
AgentsView telemetry and update checks for every subprocess, never invokes bare
multi-host sync, and never calls external insights, publishing, PostgreSQL,
DuckDB, or remote-server features. When a supported combined-usage capability
is absent from the installed CLI, it may probe the loopback REST endpoint. A
REST fallback, failed refresh, or usage disagreement is visible as a warning.

Direct token and cost values are sums of AgentsView per-message usage rows, not
stored headline totals. A headline disagreement is reported without replacing
the summed result. Child and inclusive values are consumed only from
AgentsView's combined contract; unsupported fields remain explicitly
unavailable rather than being estimated. `ended_at` is activity evidence, not
proof of finality: output remains `possibly-live` unless AgentsView supplies an
explicit finality field.

`diff` compares the normalized AgentsView result for two exact IDs. It does not
diff raw transcripts, commands, reads, skills, or parser diagnostics.

The original native parser remains in `scripts/session_inspect.py` as dormant
historical source and is not called by the active runtime. Read
[formats.md](references/formats.md) only when investigating that historical
parser.

## Checking subagent routing

Verify routing after an upgrade, a configuration change or an anomaly, from the child's own provenance; a verifier or rollout-schema mismatch is inconclusive, not proof that a spawn failed or changed route.
