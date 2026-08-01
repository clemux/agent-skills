---
name: review-test-value
description: Review planned, added, modified, failing, or existing tests for behavioral value, redundancy, brittleness, test-layer placement, and overlap with static or framework guarantees. Use when the user explicitly asks to review a test plan or test diff, simplify or prune a suite, assess duplicate or brittle tests, repair tests during a refactor, or prevent test bloat. Do not trigger merely because an ordinary implementation task includes tests; applicable AGENTS.md testing policy remains authoritative.
---

# Review Test Value

## Workflow

1. Read every applicable `AGENTS.md` and repository testing convention — including testing-policy documents they link — before judging tests.
2. Inspect the requested plan, diff, failing test, or suite together with the nearest production code and existing tests.
3. State the observable contract and the failure each candidate test can detect.
4. Check ownership, behavioral overlap, brittleness, test-layer placement, and diagnostic value.
5. Classify each candidate as **Keep**, **Delete**, **Merge**, **Rewrite**, **Move layer**, or **Manual verification**.
6. Present evidence before editing when the user is deciding items one at a time. Otherwise, make only the authorized coherent changes.
7. Run focused tests and every repository-required check. Report preserved contracts, remaining gaps, and policy deviations.

## Value checks

Apply these checks in order:

- **Repository ownership:** Retain tests for stable observable behavior owned by the repository, intended compatibility contracts, and minimal regression reproducers. Reject tests that merely restate language, standard-library, framework, schema-library, linter, or type-checker guarantees.
- **Existing protection:** Search for tests that already assert the same behavior. Execution or line-coverage overlap is only a lead; it is not proof that two tests detect the same failure.
- **Stable assertion:** Prefer domain state, structured outputs, durable boundary effects, and user-observable contracts. Avoid private calls, incidental ordering, constructor echo, defaults, mutable production inventories, and exact presentation text unless they are intentionally public contracts.
- **Cheapest useful seam:** Choose the narrowest, fastest seam that proves the contract and still produces a localizable failure. Do not apply a universal `e2e > integration > unit` or inverse hierarchy.
- **Maintenance cost:** Prefer one readable test over near-duplicate variants. Parametrize small value-only variations when failures remain clear; share repeated setup without hiding the behavior under test.
- **Refactor resistance:** Ask whether a legitimate implementation refactor should require changing the test. If so, rewrite the assertion around the contract or remove it when already protected elsewhere.

## Classification rules

- **Keep:** Protects a distinct owned behavior, edge or error path, migration, compatibility rule, transformation, or public integration contract.
- **Delete:** Tests only an external guarantee, duplicates an asserted behavior, pins incidental data, or no longer protects a live contract.
- **Merge:** Covers the same behavior with small input or configuration variations that remain readable together.
- **Rewrite:** Protects something valuable through brittle or implementation-coupled assertions.
- **Move layer:** Protects the right contract at an unnecessarily broad, slow, or ambiguous seam.
- **Manual verification:** Covers presentation or exploratory behavior that is valuable to inspect but unsuitable for stable automation.

Do not delete a test merely because its visible failure is produced by a framework or database. Keep it when it is the only evidence for a project-owned branch such as authorization, rollback, translation, or error mapping.

When a test fails after a refactor, classify the failure before choosing a verdict: regression, intended contract change, or brittle assertion, using commit messages, docstrings, and documented contracts as evidence. Never re-record an expected value, delete, or weaken a failing test just to make the suite green — it may be the only reproducer of the regression it caught. Repair the test only for intended changes and brittleness; for a regression, fix or report the production defect instead.

When reviewing multiple candidates, use a compact evidence table with columns for test, verdict, protected contract, overlap, and reason. In each Delete, Merge, or Move verdict, name the specific overlapping test, external guarantee, or policy clause — cite the governing convention rather than generic taste, so the reader can check the claim.
