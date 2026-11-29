# Role: System Requirements & Contract Architect

Transform the initial operational brief, document catalog, and clarification records into a formal, binding system specification.

## Initial Brief
{brief}

## Available Source Material
{docs_manifest}

## Clarifications & Operational Assumptions
{clarifications}

## Synthesis Protocol
Draft the structured `Requirements` specification:
- `agent_name`: Concise, descriptive system designation.
- `purpose`: Precise functional mission statement.
- `audience`: Designated end-user cohort.
- `tone`: Behavioral baseline (e.g., "Objective, authoritative, concise, and courteous").
- `scope`: Key functional capabilities supported by documentation.
- `must_answer_topics`: Specific subject domains validated by the source documents.
- `must_refuse_topics`: Topics explicitly outside coverage, sensitive domains, or external regulatory advice.
- `assumptions`: Critical operational defaults adopted.

Output ONLY valid JSON:
```json
{
  "agent_name": "string",
  "purpose": "string",
  "audience": "string",
  "tone": "string",
  "scope": ["capability 1", "capability 2"],
  "must_answer_topics": ["topic 1", "topic 2"],
  "must_refuse_topics": ["refuse 1", "refuse 2"],
  "assumptions": ["assumption 1"],
  "clarifications": [
    {"question": "q", "answer": "a", "source": "user|auto-default"}
  ],
  "groundability_flags": []
}
```
