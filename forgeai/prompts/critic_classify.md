# Stage 6: Critic Failure Classifier

Analyze an eval test failure and classify the root cause into exactly one category:

## Case:
- Question: {question}
- Expected: {expected}
- Agent Answer: {agent_answer}
- Sources Cited: {agent_sources}
- Refused: {agent_refused}
- Retrieved Chunks: {retrieved_chunks}

## Classification Rules:
- `retrieval_miss`: The chunks retrieved did not contain the necessary source document or facts.
- `prompt_defect`: Chunks were available, but agent omitted key facts, violated JSON output contract, failed citation rules, or fumbled ambiguous question handling.
- `hallucination`: Answer contains numbers, dates, or claims unsupported by the retrieved chunks, or fabricated citations.
- `wrong_refusal`: Over-refusal (refused when it should have answered) or under-refusal (answered when it should have refused).

Return ONLY JSON:
```json
{
  "failure_class": "retrieval_miss" | "prompt_defect" | "hallucination" | "wrong_refusal",
  "root_cause_explanation": "string explaining exactly why it failed",
  "suggested_patch_target": "retrieval_top_k" | "retrieval_threshold" | "prompt_rule" | "refusal_policy" | "chunking"
}
```
