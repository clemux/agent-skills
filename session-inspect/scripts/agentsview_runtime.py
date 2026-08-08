#!/usr/bin/env python3
"""AgentsView-backed runtime for the session-inspect skill."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse
from urllib.request import urlopen


TOKEN_FIELDS = (
    "input_tokens",
    "cache_read_tokens",
    "cache_write_tokens",
    "output_tokens",
    "total_tokens",
)
SAFE_ENV = {
    "AGENTSVIEW_DISABLE_UPDATE_CHECK": "1",
    "AGENTSVIEW_TELEMETRY_ENABLED": "0",
}


class InspectError(RuntimeError):
    pass


def sourced(
    value: Any,
    *,
    source: str,
    method: str,
    capability: str = "available",
    reason: str | None = None,
) -> dict[str, Any]:
    result = {
        "value": value,
        "available": capability == "available",
        "source": source,
        "method": method,
        "capability": capability,
    }
    if reason:
        result["reason"] = reason
    return result


def unavailable(*, source: str, method: str, reason: str) -> dict[str, Any]:
    return sourced(None, source=source, method=method, capability="unavailable", reason=reason)


def value(field: dict[str, Any] | None, default: Any = None) -> Any:
    if not isinstance(field, dict):
        return default
    current = field.get("value")
    return default if current is None else current


def unavailable_usage(*, source: str, method: str, reason: str) -> dict[str, dict[str, Any]]:
    return {name: unavailable(source=source, method=method, reason=reason) for name in TOKEN_FIELDS + ("cost_microdollars",)}


def sum_breakdown(
    report: dict[str, Any], *, source: str, method: str
) -> tuple[dict[str, Any], dict[str, Any]]:
    rows = report.get("breakdown")
    if not isinstance(rows, list) or not rows:
        reason = "AgentsView returned no per-message usage breakdown rows"
        return unavailable_usage(source=source, method=method, reason=reason), {}

    totals = {name: 0 for name in TOKEN_FIELDS if name != "total_tokens"}
    by_model: dict[str, dict[str, int]] = {}
    cost_by_model: dict[str, int] = {}
    cost_complete_by_model: dict[str, bool] = {}
    cost = 0
    cost_complete = True
    for row in rows:
        if not isinstance(row, dict):
            continue
        row_values = {
            "input_tokens": int(row.get("input_tokens") or 0),
            "cache_read_tokens": int(row.get("cache_read_input_tokens") or 0),
            "cache_write_tokens": int(row.get("cache_creation_input_tokens") or 0),
            "output_tokens": int(row.get("output_tokens") or 0),
        }
        for name, amount in row_values.items():
            totals[name] += amount
        model = str(row.get("model") or "unknown")
        model_totals = by_model.setdefault(model, {name: 0 for name in totals})
        for name, amount in row_values.items():
            model_totals[name] += amount
        row_cost = row.get("cost") if isinstance(row.get("cost"), dict) else {}
        if row.get("has_cost") is True and isinstance(row_cost.get("microdollars"), int):
            cost += row_cost["microdollars"]
            cost_by_model[model] = cost_by_model.get(model, 0) + row_cost["microdollars"]
            cost_complete_by_model.setdefault(model, True)
        else:
            cost_complete = False
            cost_complete_by_model[model] = False

    totals["total_tokens"] = sum(totals.values())
    usage = {
        name: sourced(amount, source=source, method=method)
        for name, amount in totals.items()
    }
    usage["cost_microdollars"] = (
        sourced(cost, source=source, method=method)
        if cost_complete
        else unavailable(
            source=source,
            method=method,
            reason="one or more AgentsView usage rows is unpriced",
        )
    )
    normalized_models: dict[str, dict[str, dict[str, Any]]] = {}
    for model, amounts in sorted(by_model.items()):
        amounts["total_tokens"] = sum(amounts.values())
        normalized_models[model] = {
            name: sourced(amount, source=source, method=method)
            for name, amount in amounts.items()
        }
        normalized_models[model]["cost_microdollars"] = (
            sourced(cost_by_model.get(model, 0), source=source, method=method)
            if cost_complete_by_model.get(model, False)
            else unavailable(
                source=source,
                method=method,
                reason="one or more AgentsView usage rows for this model is unpriced",
            )
        )
    return usage, normalized_models


def subtract_usage(
    combined: dict[str, dict[str, Any]], direct: dict[str, dict[str, Any]], *, source: str, method: str
) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for name in TOKEN_FIELDS + ("cost_microdollars",):
        combined_value = value(combined.get(name))
        direct_value = value(direct.get(name))
        if not isinstance(combined_value, int) or not isinstance(direct_value, int):
            result[name] = unavailable(
                source=source,
                method=method,
                reason="combined or direct AgentsView usage is unavailable",
            )
        else:
            result[name] = sourced(max(0, combined_value - direct_value), source=source, method=method)
    return result


class AgentsViewClient:
    def __init__(
        self,
        *,
        binary: str = "agentsview",
        rest_url: str = "http://127.0.0.1:8080",
        runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
        opener: Callable[..., Any] = urlopen,
        now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self.binary = binary
        self.rest_url = rest_url.rstrip("/")
        self.runner = runner
        self.opener = opener
        self.now = now
        self._own_only: bool | None = None

    def _run(self, arguments: list[str], *, required: bool = True) -> tuple[dict[str, Any] | None, str | None]:
        env = os.environ.copy()
        env.update(SAFE_ENV)
        try:
            completed = self.runner(
                [self.binary, *arguments],
                capture_output=True,
                text=True,
                timeout=120,
                env=env,
                check=False,
            )
        except OSError as exc:
            if required:
                raise InspectError(f"cannot execute AgentsView: {exc}") from exc
            return None, str(exc)
        if completed.returncode:
            message = completed.stderr.strip() or completed.stdout.strip() or f"exit {completed.returncode}"
            if required:
                raise InspectError(f"AgentsView {' '.join(arguments[:3])} failed: {message}")
            return None, message
        try:
            payload = json.loads(completed.stdout)
        except json.JSONDecodeError as exc:
            if required:
                raise InspectError(f"AgentsView returned invalid JSON for {' '.join(arguments[:3])}") from exc
            return None, "invalid JSON response"
        if not isinstance(payload, dict):
            if required:
                raise InspectError(f"AgentsView returned a non-object for {' '.join(arguments[:3])}")
            return None, "non-object JSON response"
        return payload, None

    def _supports_own_only(self) -> bool:
        if self._own_only is not None:
            return self._own_only
        env = os.environ.copy()
        env.update(SAFE_ENV)
        try:
            completed = self.runner(
                [self.binary, "session", "usage", "--help"],
                capture_output=True,
                text=True,
                timeout=30,
                env=env,
                check=False,
            )
            self._own_only = completed.returncode == 0 and "--own-only" in completed.stdout
        except OSError:
            self._own_only = False
        return self._own_only

    def _rest_usage(self, session_id: str) -> tuple[dict[str, Any] | None, str | None]:
        parsed = urlparse(self.rest_url)
        if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            return None, "REST fallback URL must be loopback-local HTTP"
        url = f"{self.rest_url}/api/v1/sessions/{quote(session_id, safe='')}/usage?subagents=true"
        try:
            with self.opener(url, timeout=30) as response:
                payload = json.load(response)
        except (OSError, HTTPError, URLError, json.JSONDecodeError) as exc:
            return None, str(exc)
        return (payload, None) if isinstance(payload, dict) else (None, "non-object JSON response")

    @staticmethod
    def _matches_exact(target: str, canonical: str) -> bool:
        return target == canonical or canonical.endswith(f":{target}")

    def inspect(self, target: str) -> dict[str, Any]:
        if not target or "/" in target or target.endswith(".jsonl"):
            raise InspectError("inspect requires an exact AgentsView session ID, not a transcript path")

        initial, initial_error = self._run(["session", "get", target, "--json"], required=False)
        refresh_attempted_at = self.now().isoformat()
        refresh_error: str | None = None
        if initial is None:
            _, refresh_error = self._run(["session", "sync", target, "--json"], required=False)
            detail, detail_error = self._run(["session", "get", target, "--json"], required=False)
            if detail is None:
                reason = detail_error or initial_error or refresh_error or "not indexed"
                raise InspectError(f"session not found by exact ID after local refresh: {target}: {reason}")
            canonical = str(detail.get("id") or "")
            refresh_state = "discovered-after-refresh" if refresh_error is None else "refresh-failed"
        else:
            canonical = str(initial.get("id") or "")
            _, refresh_error = self._run(["session", "sync", canonical, "--json"], required=False)
            detail, detail_error = self._run(["session", "get", canonical, "--json"], required=False)
            if detail is None:
                detail = initial
                refresh_error = refresh_error or detail_error or "post-refresh detail unavailable"
            refresh_state = "refreshed" if refresh_error is None else "refresh-failed"

        if not canonical or not self._matches_exact(target, canonical):
            raise InspectError(f"AgentsView did not resolve the exact requested ID: {target}")

        own_only = self._supports_own_only()
        direct_args = ["session", "usage", canonical, "--json"]
        if own_only:
            direct_args.insert(3, "--own-only")
        direct_report, _ = self._run(direct_args)
        assert direct_report is not None
        direct_method = "agentsview session usage --own-only" if own_only else "agentsview session usage"
        direct, direct_models = sum_breakdown(direct_report, source="agentsview-cli", method=direct_method)

        warnings: list[str] = []
        output_sum = value(direct.get("output_tokens"))
        headline = direct_report.get("total_output_tokens")
        if isinstance(output_sum, int) and isinstance(headline, int) and output_sum != headline:
            warnings.append(
                f"usage disagreement: summed breakdown output={output_sum}, stored headline output={headline}"
            )

        combined_report: dict[str, Any] | None
        combined_source: str
        combined_method: str
        if own_only:
            combined_report, combined_error = self._run(
                ["session", "usage", canonical, "--json"], required=False
            )
            combined_source = "agentsview-cli"
            combined_method = "agentsview session usage (combined)"
        else:
            combined_report, combined_error = self._rest_usage(canonical)
            combined_source = "agentsview-rest"
            combined_method = "GET /api/v1/sessions/{id}/usage?subagents=true"
            warnings.append("fallback: combined usage capability probed through local AgentsView REST")

        combined_capable = (
            isinstance(combined_report, dict)
            and isinstance(combined_report.get("breakdown"), list)
            and (
                "subagent_count" in combined_report
                or any(
                    isinstance(row, dict) and row.get("subagent_session_id")
                    for row in combined_report.get("breakdown", [])
                )
            )
        )
        if combined_capable:
            inclusive, inclusive_models = sum_breakdown(
                combined_report, source=combined_source, method=combined_method
            )
            child = subtract_usage(
                inclusive, direct, source=combined_source, method=f"{combined_method}; combined minus direct"
            )
        else:
            reason = combined_error or "AgentsView did not expose a supported combined child-usage contract"
            child = unavailable_usage(source=combined_source, method=combined_method, reason=reason)
            inclusive = unavailable_usage(source=combined_source, method=combined_method, reason=reason)
            inclusive_models = {}

        tool_report, tool_error = self._run(
            ["session", "tool-calls", canonical, "--json"], required=False
        )
        tool_count = tool_report.get("count") if isinstance(tool_report, dict) else None

        finality_key = "is_final" if "is_final" in detail else "finality" if "finality" in detail else None
        finality = (
            sourced(detail.get(finality_key), source="agentsview-cli", method="session get")
            if finality_key
            else unavailable(
                source="agentsview-cli",
                method="session get",
                reason="AgentsView did not expose explicit finality",
            )
        )
        observation_state = "final" if value(finality) is True else "possibly-live"
        if refresh_error:
            warnings.append(f"degraded refresh: {refresh_error}")

        counts = {
            "human_turn_count": sourced(
                detail.get("user_message_count"), source="agentsview-cli", method="session get"
            ) if isinstance(detail.get("user_message_count"), int) else unavailable(
                source="agentsview-cli", method="session get", reason="typed user count unavailable"
            ),
            "assistant_message_count": sourced(
                detail.get("assistant_message_count"), source="agentsview-cli", method="session get"
            ) if isinstance(detail.get("assistant_message_count"), int) else unavailable(
                source="agentsview-cli", method="session get", reason="typed assistant count unavailable"
            ),
            "tool_call_count": sourced(
                tool_count, source="agentsview-cli", method="session tool-calls"
            ) if isinstance(tool_count, int) else unavailable(
                source="agentsview-cli", method="session tool-calls", reason=tool_error or "typed tool count unavailable"
            ),
            "normalized_record_count": sourced(
                detail.get("message_count"), source="agentsview-cli", method="session get"
            ) if isinstance(detail.get("message_count"), int) else unavailable(
                source="agentsview-cli", method="session get", reason="normalized record count unavailable"
            ),
            "child_message_count": sourced(
                combined_report.get("subagent_message_count"), source=combined_source, method=combined_method
            ) if isinstance(combined_report, dict) and isinstance(combined_report.get("subagent_message_count"), int) else unavailable(
                source=combined_source, method=combined_method, reason="typed child message count unavailable"
            ),
        }

        metadata_fields = (
            "project", "machine", "cwd", "started_at", "ended_at", "created_at",
            "transcript_revision", "health_score", "health_grade", "health_score_basis",
            "quality_signals", "outcome", "outcome_confidence", "model", "effort",
        )
        metadata = {
            name: sourced(detail.get(name), source="agentsview-cli", method="session get")
            if name in detail
            else unavailable(source="agentsview-cli", method="session get", reason=f"{name} unavailable")
            for name in metadata_fields
        }
        metadata["models"] = sourced(
            sorted(direct_models),
            source="agentsview-cli",
            method=f"{direct_method}; summed breakdown model values",
        )
        combined_rows = combined_report.get("breakdown", []) if isinstance(combined_report, dict) else []
        child_ids = sorted({
            str(row["subagent_session_id"])
            for row in combined_rows
            if isinstance(row, dict) and row.get("subagent_session_id")
        })
        relationships = {
            "parent_session_id": sourced(
                detail.get("parent_session_id"), source="agentsview-cli", method="session get"
            ) if "parent_session_id" in detail else unavailable(
                source="agentsview-cli", method="session get", reason="parent session ID unavailable"
            ),
            "relationship": sourced(
                detail.get("relationship"), source="agentsview-cli", method="session get"
            ) if "relationship" in detail else unavailable(
                source="agentsview-cli", method="session get", reason="relationship type unavailable"
            ),
            "is_sidechain": sourced(
                detail.get("is_sidechain"), source="agentsview-cli", method="session get"
            ) if "is_sidechain" in detail else unavailable(
                source="agentsview-cli", method="session get", reason="sidechain state unavailable"
            ),
            "child_session_ids": sourced(
                child_ids, source=combined_source, method=combined_method
            ) if combined_capable else unavailable(
                source=combined_source,
                method=combined_method,
                reason="combined child lineage unavailable",
            ),
        }
        index_timestamp = (
            sourced(detail.get("indexed_at"), source="agentsview-cli", method="session get")
            if "indexed_at" in detail
            else unavailable(
                source="agentsview-cli",
                method="session get",
                reason="AgentsView did not expose an index timestamp",
            )
        )

        return {
            "schema_version": 1,
            "session": {
                "requested_id": sourced(target, source="caller", method="exact ID argument"),
                "id": sourced(canonical, source="agentsview-cli", method="session get"),
                "harness": sourced(detail.get("agent"), source="agentsview-cli", method="session get"),
                "finality": finality,
            },
            "observation": {
                "state": sourced(observation_state, source="session-inspect", method="explicit finality only"),
                "refresh_state": sourced(refresh_state, source="agentsview-cli", method="session sync exact ID"),
                "refresh_attempted_at": sourced(refresh_attempted_at, source="session-inspect", method="UTC clock"),
                "index_timestamp": index_timestamp,
                "session_activity_at": metadata["ended_at"],
            },
            "mode": {
                "runtime": "agentsview-only",
                "refresh": "exact-session-local",
                "cli_first": True,
                "rest_fallback": not own_only,
                "telemetry": "disabled",
                "update_checks": "disabled",
                "remote_sync": "disabled",
                "external_insights": "disabled",
                "publishing": "disabled",
            },
            "usage": {
                "direct": direct,
                "child": child,
                "inclusive": inclusive,
                "direct_by_model": direct_models,
                "inclusive_by_model": inclusive_models,
            },
            "counts": counts,
            "metadata": metadata,
            "relationships": relationships,
            "warnings": warnings,
        }


def inspect_target(target: str) -> dict[str, Any]:
    return AgentsViewClient(
        binary=os.environ.get("SESSION_INSPECT_AGENTSVIEW_BIN", "agentsview"),
        rest_url=os.environ.get("SESSION_INSPECT_AGENTSVIEW_URL", "http://127.0.0.1:8080"),
    ).inspect(target)


def compact_number(number: int | None) -> str:
    if number is None:
        return "unavailable"
    for threshold, suffix in ((1_000_000_000, "B"), (1_000_000, "M"), (1_000, "K")):
        if abs(number) >= threshold:
            return f"{number / threshold:.2f}".rstrip("0").rstrip(".") + suffix
    return str(number)


def compact_cost(microdollars: int | None) -> str:
    if microdollars is None:
        return "unavailable"
    return f"${microdollars / 1_000_000:.4f}".rstrip("0").rstrip(".")


def render_usage(usage: dict[str, dict[str, Any]]) -> str:
    return " ".join(
        f"{name.removesuffix('_tokens').replace('_', '-')}={compact_number(value(usage.get(name)))}"
        for name in TOKEN_FIELDS
        if name != "total_tokens"
    )


def render_result(result: dict[str, Any], *, verbose: bool = False) -> str:
    session = result["session"]
    usage = result["usage"]
    counts = result["counts"]
    observation = result["observation"]
    lines = [
        f"{value(session['harness'], 'unknown')} {value(session['id'], 'unknown')} | {value(observation['state'])} | refresh={value(observation['refresh_state'])}",
        "tokens "
        f"direct={compact_number(value(usage['direct']['total_tokens']))} "
        f"child={compact_number(value(usage['child']['total_tokens']))} "
        f"inclusive={compact_number(value(usage['inclusive']['total_tokens']))}",
        "cost "
        f"direct={compact_cost(value(usage['direct']['cost_microdollars']))} "
        f"child={compact_cost(value(usage['child']['cost_microdollars']))} "
        f"inclusive={compact_cost(value(usage['inclusive']['cost_microdollars']))}",
        "direct " + render_usage(usage["direct"]),
        "counts " + " ".join(
            f"{name.removesuffix('_count').replace('_', '-')}={compact_number(value(field))}"
            for name, field in counts.items()
        ),
    ]
    for warning in result["warnings"]:
        lines.append(f"warning {warning}")
    if verbose:
        metadata = result["metadata"]
        relationships = result["relationships"]
        lines.extend(
            [
                "mode " + " ".join(f"{key}={str(item).lower()}" for key, item in result["mode"].items()),
                "observation "
                f"attempted={value(observation['refresh_attempted_at'])} "
                f"indexed={value(observation['index_timestamp'], 'unavailable')} "
                f"activity={value(observation['session_activity_at'], 'unavailable')}",
                "metadata " + " ".join(
                    f"{name}={value(metadata[name], 'unavailable')}"
                    for name in ("project", "machine", "cwd", "models", "effort", "health_grade", "health_score", "outcome", "outcome_confidence")
                ),
                "relationships " + " ".join(
                    f"{name}={value(relationships[name], 'unavailable')}"
                    for name in ("parent_session_id", "relationship", "is_sidechain", "child_session_ids")
                ),
            ]
        )
        for scope in ("direct_by_model", "inclusive_by_model"):
            models = usage[scope]
            lines.append(scope.replace("_", " ") + (":" if models else ": unavailable"))
            for model, model_usage in models.items():
                lines.append(
                    f"- {model}: {render_usage(model_usage)} "
                    f"cost={compact_cost(value(model_usage.get('cost_microdollars')))}"
                )
    return "\n".join(lines)


def diff_results(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    scopes: dict[str, Any] = {}
    for scope in ("direct", "child", "inclusive"):
        fields: dict[str, Any] = {}
        for name in TOKEN_FIELDS + ("cost_microdollars",):
            left_value = value(left["usage"][scope].get(name))
            right_value = value(right["usage"][scope].get(name))
            fields[name] = sourced(
                right_value - left_value,
                source="session-inspect",
                method="right minus left AgentsView-normalized values",
            ) if isinstance(left_value, int) and isinstance(right_value, int) else unavailable(
                source="session-inspect",
                method="right minus left AgentsView-normalized values",
                reason="one or both normalized values is unavailable",
            )
        scopes[scope] = fields
    return {
        "schema_version": 1,
        "left": left["session"],
        "right": right["session"],
        "usage_delta": scopes,
        "warnings": [*left["warnings"], *right["warnings"]],
    }


def render_diff(diff: dict[str, Any]) -> str:
    lines = [
        f"left {value(diff['left']['harness'])} {value(diff['left']['id'])}",
        f"right {value(diff['right']['harness'])} {value(diff['right']['id'])}",
        "token delta (right-left) " + " ".join(
            f"{scope}={compact_number(value(diff['usage_delta'][scope]['total_tokens']))}"
            for scope in ("direct", "child", "inclusive")
        ),
    ]
    lines.extend(f"warning {warning}" for warning in diff["warnings"])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inspect exact local coding-agent sessions through AgentsView."
    )
    subparsers = parser.add_subparsers(dest="action", required=True)
    inspect = subparsers.add_parser("inspect")
    inspect.add_argument("target", help="exact AgentsView session ID")
    inspect.add_argument("--json", action="store_true")
    inspect.add_argument("-v", "--verbose", action="store_true")
    compare = subparsers.add_parser("diff")
    compare.add_argument("left", help="exact left session ID")
    compare.add_argument("right", help="exact right session ID")
    compare.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.action == "inspect":
            result = inspect_target(args.target)
            output: Any = result if args.json else render_result(result, verbose=args.verbose)
        else:
            diff = diff_results(inspect_target(args.left), inspect_target(args.right))
            output = diff if args.json else render_diff(diff)
    except InspectError as exc:
        print(f"session-inspect: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(output, indent=2, sort_keys=True) if args.json else output)
    return 0
