# Stage 1: Requirements Writer

You are ForgeAI's Requirements Synthesizer.
From the brief, document manifest, and user clarification Q&A (or auto-defaults), synthesize the formal specification.

## Brief
{brief}

## Document Manifest
{docs_manifest}

## Clarifications & Defaults
{clarifications}

## Task
Produce a structured `Requirements` JSON specification.
- Must accurately define scope, audience, tone, must_answer_topics, must_refuse_topics, and assumptions.
- Must-answer topics must reflect real topics present in the documents.
- Must-refuse topics must include out-of-scope, sensitive, or missing domain areas.

Return ONLY valid JSON matching:
```json
{
  "agent_name": "string",
  "purpose": "string",
  "audience": "string",
  "tone": "string",
  "scope": ["topic 1", "topic 2"],
  "must_answer_topics": ["topic 1", "topic 2"],
  "must_refuse_topics": ["topic 1", "topic 2"],
  "assumptions": ["assumption 1"],
  "clarifications": [
    {"question": "q", "answer": "a", "source": "user|auto-default"}
  ],
  "groundability_flags": []
}
```
