"""Unit tests for calculator AST safety, tool guard rules, chunking, and schemas."""

import pytest
from forgeai.tools import calculator, registry
from forgeai.schemas import Requirements, AgentDefinition, EvalCase, EvalExpected, EvalProvenance
from forgeai.ingest.loaders import LoadedDocument
from forgeai.ingest.chunker import chunk_document
from forgeai.stages.judge import evaluate_deterministic, run_judge_self_test
from forgeai.schemas import AgentResponse


def test_calculator_safe_arithmetic():
    res = calculator.run("150 * 3 + 25")
    assert res["error"] is None
    assert res["result"] == 475


def test_calculator_rejects_unsafe_code():
    res = calculator.run("__import__('os').system('ls')")
    assert res["error"] is not None
    assert res["result"] is None


def test_calculator_division_by_zero():
    res = calculator.run("100 / 0")
    assert res["error"] is not None
    assert "Division by zero" in res["error"]


def test_tool_guard_rejects_weather_for_hr():
    proposed = ["csv_lookup", "http_api", "calculator"]
    approved = registry.apply_tool_guard_rules(
        proposed_tools=proposed,
        brief_text="I need an assistant that answers HR policy questions for shore staff.",
        requirements_text="Annual leave, travel expenses, code of conduct",
        has_csv=False
    )
    names = [t["name"] for t in approved]
    assert "http_api" not in names # Weather must be rejected for HR!
    assert "csv_lookup" not in names # No CSV present!


def test_tool_guard_attaches_csv_and_calc_for_spares():
    proposed = ["csv_lookup", "calculator", "http_api"]
    approved = registry.apply_tool_guard_rules(
        proposed_tools=proposed,
        brief_text="I need an assistant for fleet procurement that finds spare parts and totals up orders.",
        requirements_text="part catalogue price calculations lead time",
        has_csv=True
    )
    names = [t["name"] for t in approved]
    assert "csv_lookup" in names
    assert "calculator" in names
    assert "http_api" not in names # Weather rejected since no live weather needed


def test_chunker_recursive():
    doc = LoadedDocument(
        doc_id="test.txt",
        filename="test.txt",
        doc_type="txt",
        text="Paragraph 1 content here.\n\nParagraph 2 with more details and clauses.\n\nParagraph 3."
    )
    chunks = chunk_document(doc, strategy="recursive", chunk_size=50, chunk_overlap=10)
    assert len(chunks) >= 2
    assert all(c.doc_id == "test.txt" for c in chunks)


def test_judge_deterministic_fact_recall():
    case = EvalCase(
        id="c1",
        category="answerable",
        question="What is the notice period?",
        expected=EvalExpected(
            should_refuse=False,
            source_docs=["leave_policy.pdf"],
            key_facts=["30 days", "written notice"]
        ),
        provenance=EvalProvenance()
    )
    resp = AgentResponse(
        answer="Staff must submit 30 days written notice to HR.",
        sources=["leave_policy.pdf"],
        refused=False,
        retrieved_chunks=[{"doc_id": "leave_policy.pdf", "text": "30 days written notice is mandatory."}]
    )
    det = evaluate_deterministic(case, resp)
    assert det.fact_recall == 1.0
    assert det.source_match is True
    assert det.refusal_detected is False


def test_judge_self_test_passes():
    res = run_judge_self_test()
    assert res["passed_tests"] >= 5
    assert res["self_test_passed"] is True
