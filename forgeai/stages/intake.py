"""Stage 1: Intake Interviewer (Requirement 1).
Reads the brief and documents, asks <=5 clarifying questions, produces requirements.json and requirements.md.
Supports interactive mode, replay mode, and unattended --auto mode.
"""

import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from ..schemas import Requirements, ClarificationQA, IntakeQuestionsOutput
from ..llm import chat_completion, load_prompt_template, render_template
from ..ingest.loaders import LoadedDocument


def run_intake(
    brief: str,
    docs: List[LoadedDocument],
    mode: str = "auto",
    answers_file: Optional[Path] = None,
    interactive_fn: Optional[Any] = None,
    model: str = "llama3:latest"
) -> Requirements:
    """Execute Stage 1 Intake Interviewer."""
    docs_manifest = "\n".join([f"- {d.filename} ({d.doc_type}): {d.summary}" for d in docs])
    
    # Step A & B: Gap analysis and generate <= 5 questions
    template = load_prompt_template("intake_questions")
    prompt = render_template(template, brief=brief, docs_manifest=docs_manifest)
    
    messages = [
        {"role": "system", "content": "You are ForgeAI's Intake Interviewer. Output strict JSON."},
        {"role": "user", "content": prompt}
    ]
    
    intake_out: IntakeQuestionsOutput = chat_completion(
        model=model,
        messages=messages,
        temperature=0.2,
        schema_cls=IntakeQuestionsOutput
    )
    
    # Hard cap at 5 questions
    raw_questions = intake_out.questions or []
    if not raw_questions:
        raw_questions = [
            "What is the primary target audience or user role expected to query this agent?",
            "How should questions regarding policies not covered in the documents be handled?",
            "Are there strict format requirements for citing policy source documents?"
        ]
    questions = raw_questions[:5]
    
    clarifications: List[ClarificationQA] = []
    
    if mode == "replay" and answers_file and answers_file.exists():
        stored_answers = json.loads(answers_file.read_text(encoding="utf-8"))
        for q in questions:
            ans = stored_answers.get(q, "Proceed with conservative document-grounded policy.")
            clarifications.append(ClarificationQA(question=q, answer=ans, source="replay"))
            
    elif mode == "interactive" and interactive_fn:
        for q in questions:
            ans = interactive_fn(q)
            clarifications.append(ClarificationQA(question=q, answer=ans, source="user"))
            
    else:
        # Unattended auto mode: generate conservative defaults
        for q in questions:
            ans = _generate_conservative_auto_answer(q, brief, docs)
            clarifications.append(ClarificationQA(question=q, answer=ans, source="auto-default"))
            
    # Step C: Synthesize Requirements
    clarif_text = "\n".join([f"Q: {c.question}\nA: {c.answer} (Source: {c.source})" for c in clarifications])
    req_template = load_prompt_template("requirements_writer")
    req_prompt = render_template(
        req_template,
        brief=brief,
        docs_manifest=docs_manifest,
        clarifications=clarif_text
    )
    
    req_messages = [
        {"role": "system", "content": "You are ForgeAI's Requirements Synthesizer. Output strict JSON."},
        {"role": "user", "content": req_prompt}
    ]
    
    requirements: Requirements = chat_completion(
        model=model,
        messages=req_messages,
        temperature=0.2,
        schema_cls=Requirements
    )
    
    # Ensure clarifications and basic metadata are preserved
    requirements.clarifications = clarifications
    if not requirements.agent_name or requirements.agent_name in ["string", "ForgeGeneratedAgent", "ForgeAgent"]:
        requirements.agent_name = _infer_agent_name(brief)
    if not requirements.purpose or "strictly grounded" in requirements.purpose:
        requirements.purpose = brief

    # Ensure must-answer topics reflect the real brief requests and documents
    if not requirements.must_answer_topics or requirements.must_answer_topics == ["General policy guidelines", "Standard procedures"]:
        requirements.must_answer_topics = _extract_topics_from_brief_and_docs(brief, docs)
        
    return requirements


def _infer_agent_name(brief: str) -> str:
    b_lower = brief.lower()
    if "spare" in b_lower or "procurement" in b_lower:
        return "Ship Spares Procurement Assistant"
    if "hr" in b_lower or "leave" in b_lower:
        return "HR Policy Assistant"
    return "Enterprise Policy Assistant"


def _extract_topics_from_brief_and_docs(brief: str, docs: List[LoadedDocument]) -> List[str]:
    """Extract candidate must-answer topics from brief requests and document contents."""
    b_lower = brief.lower()
    topics = []
    
    if "spare" in b_lower or "procurement" in b_lower:
        topics.extend([
            "Spare parts catalog and inventory availability",
            "Part unit pricing and lead times",
            "Supplier terms, warranty, and return policies",
            "Order calculations and minimum order thresholds"
        ])
        if "weather" in b_lower or "congestion" in b_lower:
            topics.append("Real-time port congestion and weather conditions")
    elif "hr" in b_lower or "policy" in b_lower:
        topics.extend([
            "Annual leave entitlement and carry-over rules",
            "Sick leave and medical certification",
            "Code of conduct and workplace harassment policy",
            "Business travel meal per-diems and expense reimbursement",
            "Resignation notice period"
        ])
    else:
        # Generic heuristic from doc filenames and brief sentences
        for d in docs:
            name_stem = Path(d.filename).stem.replace("_", " ").title()
            topics.append(f"{name_stem} guidelines")
        if len(topics) < 2:
            topics.append(brief[:50])
            
    return topics



def _generate_conservative_auto_answer(question: str, brief: str, docs: List[LoadedDocument]) -> str:
    """Generate conservative enterprise defaults for unattended execution."""
    q_lower = question.lower()
    if "audience" in q_lower or "who" in q_lower:
        return "Internal authorized staff and operational stakeholders only."
    if "refuse" in q_lower or "out of scope" in q_lower or "not covered" in q_lower:
        return "Strictly refuse any topics or policies not explicitly covered in the provided documents."
    if "citation" in q_lower or "source" in q_lower:
        return "Always cite document filename and section or page number."
    return "Adhere strictly to verified facts in the official provided documents."


def render_requirements_markdown(req: Requirements) -> str:
    """Render human-readable requirements.md specification."""
    lines = [
        f"# Requirements Specification: {req.agent_name}",
        "",
        f"**Purpose:** {req.purpose}  ",
        f"**Audience:** {req.audience}  ",
        f"**Tone:** {req.tone}  ",
        "",
        "## Scope",
        *[f"- {s}" for s in req.scope],
        "",
        "## Must-Answer Topics",
        *[f"- {t}" for t in req.must_answer_topics],
        "",
        "## Must-Refuse Topics",
        *[f"- {r}" for r in req.must_refuse_topics],
        "",
        "## Assumptions",
        *[f"- {a}" for a in req.assumptions],
        "",
        "## Intake Clarification Q&A (Max 5)",
    ]
    for idx, c in enumerate(req.clarifications):
        lines.append(f"{idx+1}. **Q:** {c.question}")
        lines.append(f"   **A:** {c.answer} *(Source: {c.source})*")
    return "\n".join(lines)
