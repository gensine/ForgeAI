"""Stage 3: Agent Generator (Requirement 3).
Transforms structured requirements and document manifest into a declarative agent definition:
system prompt, retrieval & chunking configs, tool selection with deterministic guards, and output contract.
"""

import json
from typing import List, Dict, Any
from ..schemas import Requirements, AgentDefinition, ToolConfig, ChunkingConfig, RetrievalConfig, OutputContract, RefusalPolicy
from ..tools.registry import list_tools, apply_tool_guard_rules
from ..llm import chat_completion, load_prompt_template, render_template
from ..ingest.loaders import LoadedDocument


def run_generator(
    requirements: Requirements,
    docs: List[LoadedDocument],
    model: str = "llama3:latest"
) -> AgentDefinition:
    """Execute Stage 3 Agent Generator."""
    has_csv = any(d.doc_type == "csv" for d in docs)
    docs_manifest = "\n".join([f"- {d.filename} ({d.doc_type}): {d.summary}" for d in docs])
    
    # 1. Tool Selection with deterministic guards
    candidate_tools = [t["name"] for t in list_tools()]
    approved_tool_dicts = apply_tool_guard_rules(
        proposed_tools=candidate_tools,
        brief_text=requirements.purpose,
        requirements_text=" ".join(requirements.scope + requirements.must_answer_topics),
        has_csv=has_csv
    )
    
    attached_tools = [
        ToolConfig(name=t["name"], config={}, reason=t["reason"])
        for t in approved_tool_dicts
    ]

    # 2. Chunking & Retrieval Parameters
    if has_csv:
        chunking = ChunkingConfig(strategy="recursive", chunk_size=500, chunk_overlap=80)
        retrieval = RetrievalConfig(mode="hybrid", top_k=4, score_threshold=0.25, rerank=False)
    else:
        chunking = ChunkingConfig(strategy="recursive", chunk_size=800, chunk_overlap=120)
        retrieval = RetrievalConfig(mode="hybrid", top_k=4, score_threshold=0.30, rerank=False)

    # 3. System Prompt Synthesis
    template = load_prompt_template("agent_prompt_writer")
    tools_desc = "\n".join([f"- {t.name}: {t.reason}" for t in attached_tools]) or "No external tools attached. Rely strictly on retrieved context."
    must_refuse_desc = "\n".join([f"- {r}" for r in requirements.must_refuse_topics])
    
    prompt = render_template(
        template,
        requirements=requirements.model_dump_json(indent=2),
        tools=tools_desc,
        must_refuse_topics=must_refuse_desc
    )
    
    messages = [
        {"role": "system", "content": "You are ForgeAI's Prompt Architect. Write a complete, strict system prompt."},
        {"role": "user", "content": prompt}
    ]
    
    raw_system_prompt = chat_completion(model=model, messages=messages, temperature=0.2)
    if not isinstance(raw_system_prompt, str) or len(raw_system_prompt.strip()) < 50:
        raw_system_prompt = _generate_default_system_prompt(requirements, attached_tools)

    # 4. Construct Output Contract & Refusal Policy
    contract = OutputContract(
        format="json",
        citation_required=True,
        refusal_message="I cannot answer this question as it falls outside my authorized policy scope."
    )
    
    refusal_policy = RefusalPolicy(
        must_refuse_topics=requirements.must_refuse_topics,
        refusal_style="polite, clear, and direct without hallucinating details"
    )

    definition = AgentDefinition(
        name=requirements.agent_name,
        version="v0",
        description=requirements.purpose,
        system_prompt=raw_system_prompt.strip(),
        chunking=chunking,
        retrieval=retrieval,
        tools=attached_tools,
        output_contract=contract,
        refusal_policy=refusal_policy,
        metadata={
            "created_by": "ForgeAI Factory",
            "model": model,
            "has_csv": has_csv,
            "tool_count": len(attached_tools)
        }
    )
    
    return definition


def _generate_default_system_prompt(req: Requirements, tools: List[ToolConfig]) -> str:
    """Deterministic fallback system prompt ensuring core compliance."""
    tools_str = ", ".join([t.name for t in tools]) if tools else "None"
    refuse_str = "\n".join([f"- {r}" for r in req.must_refuse_topics])
    
    return f"""You are {req.agent_name}, the authorized reference specialist for {req.audience}.
Your purpose is: {req.purpose}.
Tone: {req.tone}.

OPERATIONAL RULES:
1. Answer questions STRICTLY and ONLY from provided document chunks or tool outputs ({tools_str}).
2. Never invent or assume facts, policies, numbers, or dates not explicitly stated in context.
3. If context does not contain the answer, or if the question relates to the following must-refuse topics, YOU MUST REFUSE:
{refuse_str}
4. When refusing, provide a polite refusal and set "refused": true.
5. In every response, provide citations with document filename and page/row.
6. Always return ONLY valid JSON matching this output contract:
{{
  "answer": "string",
  "sources": ["doc_name (page X)"],
  "refused": false,
  "confidence": "high"
}}
"""
