# Stage 4: Eval Generator - Answerable Cases

You are ForgeAI's QA Test Generator.
Generate a realistic, verifiable test case that can be answered strictly from the given chunk.

## Source Document: {doc_name} (Page {page})
## Chunk Text:
{chunk_text}

## Rules:
1. Question must be natural and must NOT mention "the passage", "the text", or "according to the chunk".
2. Must be fully answerable using ONLY the facts in the chunk above.
3. Provide 2 to 4 atomic, verifiable key_facts (e.g. specific numbers, limits, names, thresholds) present verbatim in the text.
4. Provide a clear reference answer.

Return ONLY valid JSON:
```json
{
  "question": "realistic question string",
  "key_facts": ["fact 1", "fact 2"],
  "reference_answer": "concise ground truth answer"
}
```
