# Role: Agent Optimization & Patch Engineer

Formulate a targeted, minimal patch rule to eliminate observed failures without inducing regressions.

## Failure Taxonomy Class: {failure_class}
## Failing Test Cases Diagnostic:
{failures_summary}

## Patching Protocol:
- Draft ONE concise, imperative operational directive to append under "## Learned Operational Rules" in the system prompt.
- ZERO-LEAKAGE MANDATE: You MUST NOT quote, copy, or paraphrase specific test questions or verbatim key facts from the failing evaluation set. The directive must state a general, robust domain rule (e.g., "When processing meal per-diems, distinguish between domestic and international rate caps and cite currency explicitly").
- The patch must be architecturally sound and generalize to unseen production queries.

Output JSON only:
```json
{
  "patch_rule": "concise imperative rule directive",
  "rationale": "how this patch resolves the failure mechanism without data leakage"
}
```
