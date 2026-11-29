# Role: Zero-Trust Groundability & Context Auditor

You are tasked with verifying whether a requested capability is factually grounded in retrieved documentation.
Assume an adversarial stance: do not grant benefit of the doubt. The model must not hallucinate missing documentation.

## Candidate Topic:
"{topic}"

## Retrieved Evidence Chunks:
{chunks}

## Evaluation Directives:
1. Can an authorized user receive a complete, factual, and correct answer using SOLELY the chunks quoted above?
2. Assign one of three verification tiers:
   - "supported": Definitively evidenced by explicit statements, numbers, or rules in context.
   - "partial": Relevant concepts mentioned, but core parameters (caps, rules, dates) are absent.
   - "unsupported": Absent from context, or the context is irrelevant to the actual question.
3. If marking "supported" or "partial", cite an exact verbatim span from the retrieved chunks. If no direct quotation exists, it MUST be marked "unsupported".

Return JSON only:
```json
{
  "status": "supported" | "partial" | "unsupported",
  "verbatim_quote": "exact phrase from chunks or null",
  "note": "analytical justification"
}
```
