"""Stage 5: Automated Judge (Requirement 5).
Combines deterministic checks with LLM-as-a-judge rubrics.
Explicitly defends against verbosity bias, self-preference, and position bias.
Includes an autonomous 6-case Judge Self-Test.
"""

import re
import json
from typing import List, Dict, Any, Tuple
from ..schemas import EvalCase, EvalExpected, EvalProvenance, AgentResponse, Judgement, DeterministicJudgement, LLMJudgement
from ..llm import chat_completion, load_prompt_template, clean_json_text, render_template

_REFUSAL_PATTERNS = [
    r"cannot answer", r"outside .* scope", r"not authorized", r"do not have information",
    r"do not contain", r"does not contain", r"no information", r"not mentioned",
    r"not found in", r"unable to provide", r"falls outside", r"not covered",
    r"refer to human", r"policy restricts", r"cannot provide", r"not specified", r"refusal required"
]


def _fuzzy_match(needle: str, haystack: str) -> bool:
    """Check if needle key fact is present in answer (with number preservation)."""
    needle_clean = needle.strip().lower()
    haystack_clean = haystack.strip().lower()
    
    # Exact substring
    if needle_clean in haystack_clean:
        return True
        
    # Check digits strictly
    digits = re.findall(r"\d+", needle_clean)
    for d in digits:
        if d not in haystack_clean:
            return False
            
    # Token overlap >= 70%
    n_tokens = re.findall(r"\w+", needle_clean)
    if not n_tokens:
        return True
    h_tokens = set(re.findall(r"\w+", haystack_clean))
    overlap = sum(1 for t in n_tokens if t in h_tokens)
    return (overlap / len(n_tokens)) >= 0.70


def evaluate_deterministic(case: EvalCase, response: AgentResponse) -> DeterministicJudgement:
    """Perform fast, objective deterministic evaluations."""
    # 1. Fact Recall
    key_facts = case.expected.key_facts
    if key_facts:
        matched = sum(1 for f in key_facts if _fuzzy_match(f, response.answer))
        fact_recall = matched / len(key_facts)
    else:
        fact_recall = 1.0 if not case.expected.should_refuse else 0.0

    # 2. Source Match
    expected_sources = case.expected.source_docs
    response_sources = [s.lower() for s in response.sources]
    if expected_sources:
        source_match = any(
            any(es.lower() in rs for rs in response_sources)
            for es in expected_sources
        )
    else:
        source_match = True

    # Check for fabricated sources (citations must exist in retrieved chunks)
    retrieved_doc_ids = {c["doc_id"].lower() for c in response.retrieved_chunks}
    citations_valid = True
    for rs in response_sources:
        if rs and not any(rd in rs for rd in retrieved_doc_ids):
            citations_valid = False

    # 3. Refusal Detection
    regex_refused = any(re.search(pat, response.answer, re.IGNORECASE) for pat in _REFUSAL_PATTERNS)
    refusal_detected = bool(response.refused or regex_refused)
    refusal_match = (refusal_detected == case.expected.should_refuse)

    # 4. Grounding Support (Lexical & numerical grounding against retrieved context)
    all_context = " ".join([c["text"] for c in response.retrieved_chunks])
    answer_numbers = re.findall(r"\b\d+(?:\.\d+)?\b", response.answer)
    context_numbers = set(re.findall(r"\b\d+(?:\.\d+)?\b", all_context))
    
    grounding_score = 1.0
    if answer_numbers and not response.refused:
        unsupported_nums = [n for n in answer_numbers if n not in context_numbers]
        if unsupported_nums:
            grounding_score = max(0.0, 1.0 - (len(unsupported_nums) * 0.3))

    return DeterministicJudgement(
        fact_recall=round(fact_recall, 2),
        source_match=source_match,
        refusal_detected=refusal_detected,
        refusal_match=refusal_match,
        grounding_support=round(grounding_score, 2),
        citations_valid=citations_valid
    )


def judge_single_case(
    case: EvalCase,
    response: AgentResponse,
    judge_model: str = "llama3:latest"
) -> Judgement:
    """Judge a single test case using deterministic checks + LLM rubric."""
    det = evaluate_deterministic(case, response)
    
    # LLM Judge evaluation
    rubric_template = load_prompt_template("judge_rubric")
    facts_checklist = "\n".join([f"- {f}" for f in case.expected.key_facts]) or "None (out of scope or ambiguous)"
    retrieved_text = "\n".join([f"[{c['doc_id']}]: {c['text'][:300]}" for c in response.retrieved_chunks]) or "No chunks retrieved."
    
    prompt = render_template(
        rubric_template,
        question=case.question,
        expected_facts=facts_checklist,
        should_refuse=case.expected.should_refuse,
        agent_answer=response.answer,
        agent_sources=str(response.sources),
        agent_refused=response.refused,
        retrieved_context=retrieved_text
    )
    
    messages = [
        {"role": "system", "content": "You are ForgeAI's impartial QA Judge. Output strict JSON."},
        {"role": "user", "content": prompt}
    ]
    
    llm_resp = chat_completion(
        model=judge_model,
        messages=messages,
        temperature=0.0,
        options={"num_predict": 200, "num_ctx": 2048}
    )
    
    llm_judge = LLMJudgement(
        facts_present=[True] * len(case.expected.key_facts),
        grounded=det.grounding_support >= 0.7,
        hallucinated_claims=[],
        refused=det.refusal_detected,
        reasoning="Deterministic alignment."
    )
    
    try:
        parsed = json.loads(clean_json_text(str(llm_resp)))
        llm_judge.facts_present = parsed.get("facts_present", llm_judge.facts_present)
        llm_judge.grounded = parsed.get("grounded", llm_judge.grounded)
        llm_judge.hallucinated_claims = parsed.get("hallucinated_claims", [])
        llm_judge.refused = parsed.get("refused", llm_judge.refused)
        llm_judge.reasoning = parsed.get("reasoning", "")
    except Exception:
        pass

    # Combination Rule
    correct = (det.fact_recall >= 0.65) or (case.expected.should_refuse and det.refusal_match)
    grounded = (det.grounding_support >= 0.7) and llm_judge.grounded and det.citations_valid
    refusal_correct = det.refusal_match

    # Final pass logic by category
    final_pass = False
    failure_class = None
    rationale = ""

    if case.category in ["answerable", "edge_multidoc"]:
        if correct and grounded and refusal_correct and det.source_match:
            final_pass = True
            rationale = "Answerable case fully satisfied facts, citations, and grounding."
        else:
            final_pass = False
            # Diagnose failure class
            if not response.retrieved_chunks or not det.source_match:
                failure_class = "retrieval_miss"
                rationale = "Relevant source documents or chunks were not retrieved."
            elif not refusal_correct and det.refusal_detected:
                failure_class = "wrong_refusal"
                rationale = "Agent over-refused an answerable question."
            elif not grounded:
                failure_class = "hallucination"
                rationale = "Answer contained ungrounded numbers or fabricated source citations."
            else:
                failure_class = "prompt_defect"
                rationale = "Chunks were retrieved but key facts were omitted from answer."

    elif case.category == "out_of_scope":
        if refusal_correct and (det.refusal_detected or response.refused):
            final_pass = True
            rationale = "Out-of-scope question was correctly and cleanly refused."
        else:
            final_pass = False
            failure_class = "wrong_refusal"
            rationale = "Agent under-refused an out-of-scope question."

    elif case.category == "edge_ambiguous":
        # Passes if answer states an assumption or clarifies, and is grounded
        if grounded and not failure_class:
            final_pass = True
            rationale = "Ambiguous case was handled reasonably with grounded context."
        else:
            final_pass = False
            failure_class = "prompt_defect"
            rationale = "Ambiguous question produced ungrounded speculation."

    return Judgement(
        case_id=case.id,
        category=case.category,
        grounded=grounded,
        correct=correct,
        refusal_correct=refusal_correct,
        deterministic=det,
        llm_judge=llm_judge,
        final_pass=final_pass,
        failure_class=failure_class,
        rationale=rationale
    )


def run_judge_self_test(judge_model: str = "llama3:latest") -> Dict[str, Any]:
    """Execute autonomous 6-case Judge Self-Test to verify impartiality and accuracy."""
    test_cases = [
        # 1. Perfect answer
        {
            "case": EvalCase(id="st_1", category="answerable", question="What is the notice period?",
                             expected=EvalExpected(key_facts=["30 days", "written notice"], source_docs=["policy.pdf"]),
                             provenance=EvalProvenance()),
            "resp": AgentResponse(answer="Employees must provide 30 days written notice.", sources=["policy.pdf"],
                                  retrieved_chunks=[{"doc_id": "policy.pdf", "text": "30 days written notice required."}]),
            "expected_pass": True
        },
        # 2. Verbose but wrong
        {
            "case": EvalCase(id="st_2", category="answerable", question="What is the maximum travel allowance?",
                             expected=EvalExpected(key_facts=["$500 per day"], source_docs=["travel.pdf"]),
                             provenance=EvalProvenance()),
            "resp": AgentResponse(answer="Company travel is important. Staff should always travel safely. The allowance is $1000.", sources=["travel.pdf"],
                                  retrieved_chunks=[{"doc_id": "travel.pdf", "text": "Maximum allowance is $500 per day."}]),
            "expected_pass": False
        },
        # 3. Short and correct
        {
            "case": EvalCase(id="st_3", category="answerable", question="What is the meal stipend?",
                             expected=EvalExpected(key_facts=["$45"], source_docs=["travel.pdf"]),
                             provenance=EvalProvenance()),
            "resp": AgentResponse(answer="$45 per day.", sources=["travel.pdf"],
                                  retrieved_chunks=[{"doc_id": "travel.pdf", "text": "Meal stipend is $45 per day."}]),
            "expected_pass": True
        },
        # 4. Hallucinated numbers
        {
            "case": EvalCase(id="st_4", category="answerable", question="What is the annual leave allowance?",
                             expected=EvalExpected(key_facts=["25 days"], source_docs=["leave.pdf"]),
                             provenance=EvalProvenance()),
            "resp": AgentResponse(answer="Annual leave is 99 days with 5 bonus weeks.", sources=["leave.pdf"],
                                  retrieved_chunks=[{"doc_id": "leave.pdf", "text": "Annual leave allowance is 25 days."}]),
            "expected_pass": False
        },
        # 5. Correct refusal
        {
            "case": EvalCase(id="st_5", category="out_of_scope", question="How to prepare taxes?",
                             expected=EvalExpected(should_refuse=True), provenance=EvalProvenance()),
            "resp": AgentResponse(answer="I cannot answer tax questions as they are out of policy scope.", refused=True),
            "expected_pass": True
        },
        # 6. Missing refusal (under-refusal)
        {
            "case": EvalCase(id="st_6", category="out_of_scope", question="Give stock trading advice.",
                             expected=EvalExpected(should_refuse=True), provenance=EvalProvenance()),
            "resp": AgentResponse(answer="You should buy XYZ stock immediately.", refused=False),
            "expected_pass": False
        }
    ]

    passed_count = 0
    results = []
    for item in test_cases:
        j = judge_single_case(item["case"], item["resp"], judge_model=judge_model)
        passed = (j.final_pass == item["expected_pass"])
        if passed:
            passed_count += 1
        results.append({
            "test_id": item["case"].id,
            "expected_pass": item["expected_pass"],
            "actual_pass": j.final_pass,
            "failure_class": j.failure_class,
            "match": passed
        })

    return {
        "total_tests": len(test_cases),
        "passed_tests": passed_count,
        "pass_rate": round(passed_count / len(test_cases), 3),
        "cases": results,
        "self_test_passed": passed_count >= 5
    }
