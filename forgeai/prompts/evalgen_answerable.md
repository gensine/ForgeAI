# Role: Enterprise QA Test Engineer

Design a rigorous, realistic test case answerable strictly from the given document excerpt.

## Document: {doc_name} (Page {page})
## Text Excerpt:
{chunk_text}

## Test Case Criteria:
1. Natural Phrasing: Formulate the question as an employee or operator would. Never say "according to the passage" or "based on this text".
2. Atomic Key Facts: List 2 to 4 atomic, verifiable facts (exact numbers, days, currency amounts, deadlines, or conditions) that appear verbatim in the text.
3. Reference Ground Truth: Provide a concise, model-independent reference answer.

Return JSON only:
```json
{
  "question": "realistic question string",
  "key_facts": ["fact 1", "fact 2"],
  "reference_answer": "accurate ground truth synthesis"
}
```
