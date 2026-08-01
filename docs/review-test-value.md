# Review test value

Reviews planned, changed, failing, or existing tests for whether they protect stable behavior owned
by the repository without duplicating another test or an external guarantee.

## Workflow

1. Read the repository's testing policy and inspect the relevant production code and existing tests.
2. Identify the observable contract and failure each candidate test detects.
3. Check ownership, overlap, assertion stability, test-layer placement, and maintenance cost.
4. Classify each candidate as Keep, Delete, Merge, Rewrite, Move layer, or Manual verification.
5. Make only authorized changes, run the focused tests and required repository checks, and report
   preserved contracts and remaining gaps.

The skill prefers the cheapest seam that proves a contract; it does not impose a universal unit,
integration, or end-to-end hierarchy. Coverage overlap is evidence to investigate, not proof that
two tests protect the same behavior. Repository `AGENTS.md` instructions remain authoritative.

See [`SKILL.md`](../review-test-value/SKILL.md) for the complete decision rubric.
