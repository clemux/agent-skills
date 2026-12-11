# Skill catalog

Default roots come from [`install.conf.sample`](../install.conf.sample). A machine's local
`install.conf` may differ.

| Skill | Summary | Default roots |
| --- | --- | --- |
| [accessibility-testing](accessibility-testing.md) | Historical accessibility checks for a Quasar project | none |
| [braindump-intake](braindump-intake.md) | Turns multi-item braindumps into reviewed atomic outcomes | claude, codex, agents |
| [debug-inference](debug-inference.md) | Vendored from NVIDIA OpenShell: debugs inference through attached providers and native endpoints | claude, codex, agents |
| [debug-openshell-cluster](debug-openshell-cluster.md) | Vendored from NVIDIA OpenShell: debugs unhealthy or unreachable OpenShell gateways | claude, codex, agents |
| [generate-sandbox-policy](generate-sandbox-policy.md) | Vendored from NVIDIA OpenShell: writes OpenShell sandbox network policies | claude, codex, agents |
| [gh-issues](gh-issues.md) | Helps agents retrieve GitHub issues with `gh` | claude |
| [gh-pr-review-comments](gh-pr-review-comments.md) | Historical helpers for inline pull-request review comments | none |
| [git-gtr-worktrees](git-gtr-worktrees.md) | Creates, inspects, and cleans up worktrees with `git gtr` | claude, codex, agents |
| [gpt-5.6-prompting](gpt-5.6-prompting.md) | Experimental GPT-5.6 prompting guidance for delegation from Claude Code | claude |
| [haiku](haiku.md) | Runs the prompt in a Haiku subagent (`/haiku`) | claude |
| [herdr-agent-panes](herdr-agent-panes.md) | Delegates work to a Claude Code agent in a split `herdr` pane, hosted or local model | claude, codex, agents |
| [langfuse-prompts](langfuse-prompts.md) | Reads a prompt kept in Langfuse and publishes a new version of it with the `production` label | claude, codex, agents |
| [langfuse-skills](langfuse-skills.md) | Reloads skills kept in Langfuse into the running session (`/langfuse-skills`) | claude, codex, agents |
| [obsidian-personal](obsidian-personal.md) | Temporary, machine-specific Obsidian adapter | claude, codex, agents |
| [openshell-cli](openshell-cli.md) | Vendored from NVIDIA OpenShell: guides use of the `openshell` CLI | claude, codex, agents |
| [openspec-review](openspec-review.md) | Gets the user's approval of an OpenSpec change, its proposal and then its design, before implementing it | claude, codex, agents |
| [plan-mode-tdd](plan-mode-tdd.md) | Structures plan-mode output as a TDD sequence | none |
| [pytest-profiling](pytest-profiling.md) | Diagnoses and fixes slow pytest suites | claude, codex, agents |
| [review-test-value](review-test-value.md) | Reviews tests for behavioral value, redundancy, and brittleness | claude, codex, agents |
| [retro](retro.md) | Guided end-of-session retrospective with pluggable storage backends | claude, codex, agents |
| [s3-troubleshooting](s3-troubleshooting.md) | S3 troubleshooting notes the author no longer uses | none |
| [session-inspect](session-inspect.md) | Inspects and compares exact Claude, Codex, and OMP sessions through AgentsView | claude, codex, agents |
| [skill-evaluator](skill-evaluator.md) | Work-in-progress extraction of skill evaluation tooling for Codex | codex |
| [sonnet](sonnet.md) | Runs the prompt in a Sonnet subagent (`/sonnet`) | claude |
| [workflow-fanout-checklist](workflow-fanout-checklist.md) | Reviews Claude Workflow fan-out scripts before they run | claude |
| [worktree-compat](worktree-compat.md) | Fixes tooling that breaks in Claude Code worktrees | claude |
