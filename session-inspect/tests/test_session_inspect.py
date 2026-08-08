import importlib.util
import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch


SCRIPTS = Path(__file__).parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
RUNTIME_SPEC = importlib.util.spec_from_file_location("agentsview_runtime", SCRIPTS / "agentsview_runtime.py")
RUNTIME = importlib.util.module_from_spec(RUNTIME_SPEC)
assert RUNTIME_SPEC.loader
RUNTIME_SPEC.loader.exec_module(RUNTIME)
SCRIPT_SPEC = importlib.util.spec_from_file_location("session_inspect", SCRIPTS / "session_inspect.py")
SCRIPT = importlib.util.module_from_spec(SCRIPT_SPEC)
assert SCRIPT_SPEC.loader
SCRIPT_SPEC.loader.exec_module(SCRIPT)


def completed(args, payload=None, *, returncode=0, stderr=""):
    stdout = json.dumps(payload) if payload is not None else ""
    return subprocess.CompletedProcess(args, returncode, stdout, stderr)


def usage(rows, **extra):
    return {
        "total_output_tokens": sum(row.get("output_tokens", 0) for row in rows),
        "breakdown_count": len(rows),
        "breakdown": rows,
        **extra,
    }


def row(*, model="model-a", input_tokens=10, output_tokens=4, cache_read=3, cache_write=2, cost=7, child=None):
    result = {
        "model": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cache_read_input_tokens": cache_read,
        "cache_creation_input_tokens": cache_write,
        "has_cost": True,
        "cost": {"microdollars": cost},
    }
    if child:
        result["subagent_session_id"] = child
    return result


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return io.StringIO(json.dumps(self.payload))

    def __exit__(self, *_):
        return False


class FakeRunner:
    def __init__(self, *, agent="claude", own_only=True, refresh_error=None, missing_once=False, direct=None, combined=None):
        self.agent = agent
        self.own_only = own_only
        self.refresh_error = refresh_error
        self.missing_once = missing_once
        self.get_calls = 0
        self.direct = direct or usage([row()])
        self.combined = combined or self.direct
        self.calls = []

    def __call__(self, args, **kwargs):
        self.calls.append((args, kwargs))
        command = args[1:]
        if command == ["session", "usage", "--help"]:
            help_text = "      --own-only" if self.own_only else "usage help"
            return subprocess.CompletedProcess(args, 0, help_text, "")
        if command[:2] == ["session", "get"]:
            self.get_calls += 1
            if self.missing_once and self.get_calls == 1:
                return completed(args, returncode=1, stderr="not found")
            requested = command[2]
            bare = requested.split(":", 1)[-1]
            detail = {
                "id": f"{self.agent}:{bare}" if self.agent in {"codex", "omp"} else bare,
                "agent": self.agent,
                "project": "demo",
                "machine": "local",
                "cwd": "/repo",
                "started_at": "2026-08-08T10:00:00Z",
                "ended_at": "2026-08-08T10:05:00Z",
                "message_count": 9,
                "user_message_count": 2,
                "health_grade": "A",
                "health_score": 95,
                "outcome": "unknown",
                "outcome_confidence": "low",
            }
            return completed(args, detail)
        if command[:2] == ["session", "sync"]:
            if self.refresh_error:
                return completed(args, returncode=1, stderr=self.refresh_error)
            return completed(args, {"synced": True})
        if command[:2] == ["session", "usage"]:
            return completed(args, self.direct if "--own-only" in command else self.combined)
        if command[:2] == ["session", "tool-calls"]:
            return completed(args, {"count": 3, "tool_calls": []})
        raise AssertionError(f"unexpected command: {command}")


class AgentsViewRuntimeTests(unittest.TestCase):
    def client(self, runner, opener=None):
        return RUNTIME.AgentsViewClient(
            runner=runner,
            opener=opener or (lambda *_args, **_kwargs: FakeResponse({})),
            now=lambda: datetime(2026, 8, 8, 12, 0, tzinfo=timezone.utc),
        )

    def test_exact_id_lookup_supports_claude_codex_and_omp(self):
        for agent in ("claude", "codex", "omp"):
            with self.subTest(agent=agent):
                target = "00000000-0000-4000-8000-000000000001"
                result = self.client(FakeRunner(agent=agent)).inspect(target)
                self.assertEqual(RUNTIME.value(result["session"]["harness"]), agent)
                self.assertTrue(RUNTIME.value(result["session"]["id"]).endswith(target))
                self.assertEqual(RUNTIME.value(result["observation"]["refresh_state"]), "refreshed")

    def test_outbound_features_are_disabled_for_every_cli_call(self):
        runner = FakeRunner(agent="omp")
        result = self.client(runner).inspect("00000000-0000-4000-8000-000000000001")
        for _args, kwargs in runner.calls:
            self.assertEqual(kwargs["env"]["AGENTSVIEW_TELEMETRY_ENABLED"], "0")
            self.assertEqual(kwargs["env"]["AGENTSVIEW_DISABLE_UPDATE_CHECK"], "1")
        self.assertEqual(result["mode"]["remote_sync"], "disabled")
        self.assertEqual(result["mode"]["external_insights"], "disabled")
        self.assertEqual(result["mode"]["publishing"], "disabled")

    def test_direct_usage_is_summed_from_breakdown_and_warns_on_headline_disagreement(self):
        report = usage([row(input_tokens=5, output_tokens=2), row(input_tokens=7, output_tokens=3)])
        report["total_output_tokens"] = 99
        result = self.client(FakeRunner(direct=report, combined=report)).inspect(
            "00000000-0000-4000-8000-000000000001"
        )
        direct = result["usage"]["direct"]
        self.assertEqual(RUNTIME.value(direct["input_tokens"]), 12)
        self.assertEqual(RUNTIME.value(direct["output_tokens"]), 5)
        self.assertEqual(RUNTIME.value(direct["total_tokens"]), 27)
        self.assertIn("summed breakdown output=5, stored headline output=99", result["warnings"][0])

    def test_new_cli_combined_contract_produces_child_and_inclusive_usage(self):
        own_row = row(input_tokens=10, output_tokens=4, cost=7)
        child_row = row(model="model-b", input_tokens=6, output_tokens=2, cache_read=1, cache_write=0, cost=5, child="agent-child")
        direct = usage([own_row])
        combined = usage([own_row, child_row], subagent_count=1)
        result = self.client(FakeRunner(direct=direct, combined=combined)).inspect(
            "00000000-0000-4000-8000-000000000001"
        )
        self.assertEqual(RUNTIME.value(result["usage"]["direct"]["total_tokens"]), 19)
        self.assertEqual(RUNTIME.value(result["usage"]["child"]["total_tokens"]), 9)
        self.assertEqual(RUNTIME.value(result["usage"]["inclusive"]["total_tokens"]), 28)
        self.assertEqual(RUNTIME.value(result["usage"]["child"]["cost_microdollars"]), 5)
        self.assertEqual(set(result["usage"]["inclusive_by_model"]), {"model-a", "model-b"})
        self.assertEqual(
            RUNTIME.value(result["usage"]["inclusive_by_model"]["model-b"]["cost_microdollars"]),
            5,
        )
        self.assertEqual(
            RUNTIME.value(result["relationships"]["child_session_ids"]),
            ["agent-child"],
        )

    def test_degraded_cli_uses_rest_fallback_and_marks_missing_combined_contract(self):
        direct = usage([row()])
        runner = FakeRunner(own_only=False, direct=direct)
        opener = lambda *_args, **_kwargs: FakeResponse({**direct, "breakdown": []})
        result = self.client(runner, opener).inspect("00000000-0000-4000-8000-000000000001")
        self.assertFalse(result["usage"]["child"]["total_tokens"]["available"])
        self.assertTrue(result["mode"]["rest_fallback"])
        self.assertTrue(any(item.startswith("fallback:") for item in result["warnings"]))

    def test_missing_index_refreshes_then_resolves(self):
        runner = FakeRunner(agent="codex", missing_once=True)
        result = self.client(runner).inspect("00000000-0000-4000-8000-000000000001")
        self.assertEqual(RUNTIME.value(result["observation"]["refresh_state"]), "discovered-after-refresh")
        commands = [call[0][1:3] for call in runner.calls]
        self.assertEqual(commands[:3], [["session", "get"], ["session", "sync"], ["session", "get"]])

    def test_refresh_failure_keeps_indexed_archive_with_degraded_warning(self):
        result = self.client(FakeRunner(refresh_error="source file archived")).inspect(
            "00000000-0000-4000-8000-000000000001"
        )
        self.assertEqual(RUNTIME.value(result["observation"]["refresh_state"]), "refresh-failed")
        self.assertTrue(any(item.startswith("degraded refresh:") for item in result["warnings"]))

    def test_typed_counts_are_not_conflated(self):
        result = self.client(FakeRunner()).inspect("00000000-0000-4000-8000-000000000001")
        counts = result["counts"]
        self.assertEqual(RUNTIME.value(counts["human_turn_count"]), 2)
        self.assertEqual(RUNTIME.value(counts["normalized_record_count"]), 9)
        self.assertEqual(RUNTIME.value(counts["tool_call_count"]), 3)
        self.assertFalse(counts["assistant_message_count"]["available"])
        self.assertFalse(counts["child_message_count"]["available"])

    def test_json_normalized_fields_include_source_and_method(self):
        result = self.client(FakeRunner()).inspect("00000000-0000-4000-8000-000000000001")
        groups = [
            result["session"],
            result["observation"],
            result["counts"],
            result["metadata"],
            result["relationships"],
        ]
        groups.extend(result["usage"][scope] for scope in ("direct", "child", "inclusive"))
        for group in groups:
            for field in group.values():
                self.assertIn("source", field)
                self.assertIn("method", field)
                self.assertIn("available", field)
                self.assertIn("capability", field)

    def test_active_runtime_never_invokes_native_parsers(self):
        fixture = self.client(FakeRunner()).inspect("00000000-0000-4000-8000-000000000001")
        stdout = io.StringIO()
        with patch.object(SCRIPT, "inspect_codex", side_effect=AssertionError("native parser called")), patch.object(
            SCRIPT, "inspect_claude", side_effect=AssertionError("native parser called")
        ), patch.object(SCRIPT.agentsview_runtime, "inspect_target", return_value=fixture), redirect_stdout(stdout):
            status = SCRIPT.main(["inspect", "00000000-0000-4000-8000-000000000001", "--json"])
        self.assertEqual(status, 0)
        self.assertEqual(json.loads(stdout.getvalue())["mode"]["runtime"], "agentsview-only")

    def test_exact_lookup_rejects_transcript_paths(self):
        with self.assertRaisesRegex(RUNTIME.InspectError, "exact AgentsView session ID"):
            self.client(FakeRunner()).inspect("/tmp/session.jsonl")

    def test_diff_compares_normalized_agentsview_usage(self):
        left = self.client(FakeRunner(direct=usage([row(output_tokens=2)]), combined=usage([row(output_tokens=2)]))).inspect(
            "00000000-0000-4000-8000-000000000001"
        )
        right = self.client(FakeRunner(direct=usage([row(output_tokens=7)]), combined=usage([row(output_tokens=7)]))).inspect(
            "00000000-0000-4000-8000-000000000002"
        )
        diff = RUNTIME.diff_results(left, right)
        self.assertEqual(RUNTIME.value(diff["usage_delta"]["direct"]["output_tokens"]), 5)


if __name__ == "__main__":
    unittest.main()
