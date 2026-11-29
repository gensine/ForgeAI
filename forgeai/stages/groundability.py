"""Stage 2: Groundability Guard (Requirement 2).
Checks whether documents support the asks in the brief.
Catches hallucinations before generation, moves ungroundable topics to must-refuse,
and halts execution on major brief-document mismatches (>50% unsupported).
"""

import re
import json
from typing import List, Dict, Any, Tuple
from ..schemas import Requirements, Flag, GroundabilityReport
from ..ingest.index import HybridIndex
from ..llm import chat_completion, load_prompt_template, clean_json_text, render_template


def run_groundability_guard(
    requirements: Requirements,
    index: HybridIndex,
    ground_min_score: float = 0.30,
    force: bool = False,
    model: str = "llama3:latest"
) -> Tuple[Requirements, GroundabilityReport]:
    """Execute Stage 2 Groundability verification."""
    flags: List[Flag] = []
    supported_topics: List[str] = []
    partial_topics: List[str] = []
    unsupported_topics: List[str] = []
    
    topics_to_check = list(requirements.must_answer_topics)
    if not topics_to_check:
        topics_to_check = requirements.scope or ["General policy questions"]

    template = load_prompt_template("groundability_check")

    for topic in topics_to_check:
        # Probe queries against hybrid index
        chunks = index.retrieve(topic, mode="hybrid", top_k=3, score_threshold=0.0)
        
        if not chunks:
            flag = Flag(
                topic=topic,
                status="unsupported",
                note="No document chunks found during probe retrieval.",
                evidence_chunks=[]
            )
            flags.append(flag)
            unsupported_topics.append(topic)
            continue

        max_score = max([c.get("score", 0.0) for c in chunks])
        
        # Deterministic gate: if retrieval score is very low, mark unsupported
        if max_score < ground_min_score:
            flag = Flag(
                topic=topic,
                status="unsupported",
                note=f"Retrieval score {max_score:.3f} below groundability threshold ({ground_min_score}).",
                evidence_chunks=[c["chunk_id"] for c in chunks]
            )
            flags.append(flag)
            unsupported_topics.append(topic)
            continue

        # Format chunks for LLM verification
        formatted_chunks = "\n\n".join([
            f"[Chunk {c['chunk_id']} from {c['doc_id']} Page {c['page']}]\n{c['text']}"
            for c in chunks
        ])
        
        prompt = render_template(template, topic=topic, chunks=formatted_chunks)
        messages = [
            {"role": "system", "content": "You are ForgeAI's Groundability Guard. Be strict and distrustful. Output strict JSON."},
            {"role": "user", "content": prompt}
        ]
        
        resp = chat_completion(model=model, messages=messages, temperature=0.0, options={"num_predict": 150, "num_ctx": 2048})
        status = "supported"
        verbatim_quote = None
        note = "Verified against document chunks."
        
        try:
            parsed = json.loads(clean_json_text(str(resp)))
            status = parsed.get("status", "supported")
            verbatim_quote = parsed.get("verbatim_quote")
            note = parsed.get("note", note)
        except Exception:
            pass

        # Robust Grounding & Quote Validation (distrust pipeline check)
        all_chunk_text = " ".join([c["text"] for c in chunks])
        norm_corpus = " ".join(all_chunk_text.split()).lower()
        topic_words = [w for w in re.findall(r"\w+", topic.lower()) if len(w) > 3]
        overlap_count = sum(1 for w in topic_words if w in norm_corpus)
        topic_overlap = overlap_count / max(1, len(topic_words))

        if topic_overlap < 0.30:
            status = "unsupported"
            note = f"Core topic keywords for '{topic}' absent from retrieved chunks."
        elif verbatim_quote:
            norm_quote = " ".join(str(verbatim_quote).strip().split()).lower()
            q_words = [w for w in re.findall(r"\w+", norm_quote) if len(w) > 3]
            q_match = sum(1 for w in q_words if w in norm_corpus) / max(1, len(q_words)) if q_words else 0.0
            if norm_quote not in norm_corpus and q_match < 0.60:
                status = "unsupported"
                note = f"Fabricated quote: terms not substantiated in actual context."
            else:
                status = "supported"
                note = "Verified against document chunks."
        else:
            status = "supported" if topic_overlap >= 0.40 else "partial"
            note = "Verified via lexical context grounding."

        flag = Flag(
            topic=topic,
            status=status,
            evidence_chunks=[c["chunk_id"] for c in chunks],
            note=note,
            verbatim_quote=verbatim_quote
        )
        flags.append(flag)
        
        if status == "supported":
            supported_topics.append(topic)
        elif status == "partial":
            partial_topics.append(topic)
        else:
            unsupported_topics.append(topic)

    total = len(topics_to_check)
    support_rate = (len(supported_topics) + 0.5 * len(partial_topics)) / max(1, total)
    
    # Check for severe mismatch (> 50% unsupported)
    unsupported_ratio = len(unsupported_topics) / max(1, total)
    halt_triggered = False
    halt_reason = None
    if unsupported_ratio > 0.5:
        halt_triggered = True
        halt_reason = (
            f"Groundability Guard halted build: {len(unsupported_topics)}/{total} "
            f"({unsupported_ratio*100:.1f}%) must-answer topics are completely unsupported by the provided documents."
        )

    # Move unsupported topics to must_refuse_topics
    updated_must_answer = [t for t in requirements.must_answer_topics if t not in unsupported_topics]
    updated_must_refuse = list(requirements.must_refuse_topics)
    for ut in unsupported_topics:
        if ut not in updated_must_refuse:
            updated_must_refuse.append(ut)
            
    requirements.must_answer_topics = updated_must_answer
    requirements.must_refuse_topics = updated_must_refuse
    requirements.groundability_flags = flags

    report = GroundabilityReport(
        overall_support_rate=round(support_rate, 3),
        total_topics_checked=total,
        supported_topics=supported_topics,
        partial_topics=partial_topics,
        unsupported_topics=unsupported_topics,
        flags=flags,
        halt_triggered=halt_triggered and not force,
        halt_reason=halt_reason
    )
    
    return requirements, report
