# Role: Complex Scenario QA Architect

## Mode: {mode}

## Context A (Doc: {doc_1}, Page {page_1}):
{chunk_1}

## Context B (Doc: {doc_2}, Page {page_2}):
{chunk_2}

## Synthesis Objectives:
- If mode is "edge_ambiguous": Frame a query with conversational ambiguity (omitted antecedent, vague pronoun, or multiple interpretations). The agent must qualify its answer with a stated assumption rather than making an unverified guess.
- If mode is "edge_multidoc": Construct a realistic question whose complete resolution requires cross-referencing and synthesizing distinct provisions across BOTH contexts.

Return JSON only:
```json
{
  "question": "synthesized question string",
  "key_facts": ["fact from context A", "fact from context B"],
  "reference_answer": "cross-document ground truth",
  "source_docs": ["{doc_1}", "{doc_2}"]
}
```
