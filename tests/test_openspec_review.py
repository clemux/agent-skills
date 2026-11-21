import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "openspec-review/scripts/review-pane"
LOADER = importlib.machinery.SourceFileLoader("review_pane", str(SCRIPT))
REVIEW = importlib.util.module_from_spec(
    importlib.util.spec_from_loader(LOADER.name, LOADER)
)
LOADER.exec_module(REVIEW)


def pane_response(generation=1):
    return {
        "items": [
            {
                "id": "origin",
                "status": "running",
                "detail": {
                    "harness": {
                        "pid": 100,
                        "birth": "start",
                        "managed": {
                            "launch_id": "launch",
                            "conversation": {
                                "id": "thread",
                                "source": "codex_start",
                                "generation": generation,
                            },
                        },
                    }
                },
            }
        ]
    }


class ReviewRelayTests(unittest.TestCase):
    def test_kitty_uses_origin_socket_without_relay_credentials(self):
        with tempfile.TemporaryDirectory() as change_dir:
            (Path(change_dir) / "proposal.md").write_text("# Proposal\n")
            environment = {
                "BKPR_PANE_ID": "origin",
                "BKPR_SESSION_NAME": "origin-session",
                "BKPR_SOCKET": "/fixture/session.sock",
                "BKPR_AGENT_RELAY_SOCKET": "/fixture/relay.sock",
                "BKPR_AGENT_RELAY_TOKEN": "fixture-token",
                "DISPLAY": ":fixture",
            }
            with (
                patch.dict(os.environ, environment, clear=True),
                patch.object(REVIEW.shutil, "which", side_effect=lambda name: name),
                patch.object(REVIEW.subprocess, "run") as run,
                patch.object(REVIEW.subprocess, "Popen") as kitty,
                contextlib.redirect_stdout(io.StringIO()),
            ):
                run.return_value = subprocess.CompletedProcess(
                    [], 0, json.dumps(pane_response()), ""
                )
                REVIEW.open_review(change_dir)

        for child in (run, kitty):
            argv = child.call_args.args[0]
            self.assertEqual(
                argv[argv.index("--socket") + 1], environment["BKPR_SOCKET"]
            )
            self.assertNotIn("--session", argv)
            self.assertNotIn("BKPR_AGENT_RELAY_SOCKET", child.call_args.kwargs["env"])
            self.assertNotIn("BKPR_AGENT_RELAY_TOKEN", child.call_args.kwargs["env"])

    def test_rejected_paste_keeps_decision_visible_without_sending_enter(self):
        output = io.StringIO()
        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(
                REVIEW,
                "call",
                side_effect=[pane_response(), pane_response(), {"accepted": False}],
            ) as call,
            patch.object(REVIEW, "render"),
            patch("builtins.input", side_effect=["a", ""]) as prompt,
            contextlib.redirect_stdout(output),
        ):
            origin = REVIEW.inspect_origin("origin", "/fixture/session.sock")
            REVIEW.show_review(
                "fixture-change", "origin", "/fixture/session.sock", origin, "viewer"
            )

        self.assertEqual(
            [c.args[0] for c in call.call_args_list],
            ["session.inspect", "session.inspect", "input.paste"],
        )
        self.assertIn("[openspec-review] Approved: fixture-change", output.getvalue())
        self.assertEqual(prompt.call_count, 2)

    def test_conversation_rebind_blocks_enter_after_paste(self):
        with patch.object(
            REVIEW,
            "call",
            side_effect=[
                pane_response(),
                pane_response(),
                {"accepted": True},
                pane_response(generation=2),
            ],
        ) as call:
            origin = REVIEW.inspect_origin("origin", "/fixture/session.sock")
            with self.assertRaisesRegex(
                RuntimeError, "originating pane or conversation changed"
            ):
                REVIEW.relay("origin", "/fixture/session.sock", origin, "approval")

        self.assertEqual(
            [c.args[0] for c in call.call_args_list],
            [
                "session.inspect",
                "session.inspect",
                "input.paste",
                "session.inspect",
            ],
        )
