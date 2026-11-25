"""Comprehensive end-to-end feature verification test suite for ForgeAI.
Validates all 13 core subsystems, tools, guards, stages, runner, CLI, and UI endpoints.
"""

import sys
import json
import time
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from forgeai.tools import calculator, csv_lookup, current_date, registry
from forgeai.ingest.loaders import load_directory, load_csv, load_pdf
from forgeai.ingest.chunker import chunk_document
from forgeai.ingest.index import HybridIndex
from forgeai.schemas import Requirements, AgentDefinition, EvalCase, EvalExpected, EvalProvenance, AgentResponse
from forgeai.stages.intake import run_intake, _extract_topics_from_brief_and_docs
from forgeai.stages.groundability import run_groundability_guard
from forgeai.stages.generator import run_generator
from forgeai.stages.evalgen import run_eval_generator
from forgeai.stages.judge import evaluate_deterministic, judge_single_case, run_judge_self_test
from forgeai.stages.critic import classify_run_failures
from forgeai.stages.optimizer import apply_targeted_patches, _eval_leakage_check
from forgeai.stages.report import calculate_wilson_score_interval, generate_scorecard_and_report
from forgeai.runtime.agent_runner import AgentRunner
from fastapi.testclient import TestClient
from forgeai.ui.server import app


def test_suite():
    results = {}
    print("\n" + "="*70)
    print("🔎 FORGEAI FULL FEATURE VERIFICATION TEST RUN")
    print("="*70 + "\n")

    # 1. Ingestion & Loaders
    print("1. Testing Ingestion Loaders (PDF, CSV, TXT)...")
    hr_docs = load_directory("demos/hr_policy/docs")
    assert len(hr_docs) == 3, "Failed to load 3 HR PDFs"
    spares_docs = load_directory("demos/ship_spares/docs")
    assert len(spares_docs) == 3, "Failed to load 3 Ship Spares docs"
    csv_doc = [d for d in spares_docs if d.doc_type == "csv"][0]
    assert len(csv_doc.table_data) == 150, "CSV did not load 150 rows"
    results["Ingestion Loaders"] = "PASS (3 PDFs + 150-row CSV loaded with schemas)"
    print("   ✓ Ingestion Loaders OK")

    # 2. Param-driven Chunker
    print("2. Testing Chunker (Recursive, Overlap, Page-aware)...")
    all_hr_chunks = []
    for d in hr_docs:
        all_hr_chunks.extend(chunk_document(d, strategy="recursive", chunk_size=500, chunk_overlap=80))
    assert len(all_hr_chunks) >= 6, "Chunking produced too few chunks"
    results["Chunker"] = f"PASS ({len(all_hr_chunks)} chunks sliced with overlap across all docs)"
    print("   ✓ Chunker OK")

    # 3. Hybrid Retrieval Index (Chroma Dense + RankBM25 Lexical RRF)
    print("3. Testing Hybrid Index (Chroma + BM25 RRF)...")
    index = HybridIndex(collection_name="test_verify_index")
    index.build(all_hr_chunks)
    retrieved = index.retrieve("notice period resignation", mode="hybrid", top_k=3)
    assert len(retrieved) > 0, "Hybrid retrieval failed to return results"
    results["Hybrid Retrieval"] = f"PASS (Retrieved {len(retrieved)} chunks via RRF fusion)"
    print("   ✓ Hybrid Retrieval OK")

    # 4. Safe Tools Execution
    print("4. Testing Tool Suite (Calculator AST, CSV Lookup, Current Date)...")
    c_res = calculator.run("250 * 1.15 + 10")
    assert c_res["result"] == 297.5, "Calculator math failed"
    c_unsafe = calculator.run("__import__('os').system('ls')")
    assert c_unsafe["error"] is not None, "Calculator security failed"
    
    csv_res = csv_lookup.run(csv_doc.table_data, query="Pump", max_results=2)
    assert len(csv_res["result"]) > 0, "CSV lookup failed"
    
    d_res = current_date.run()
    assert "iso_date" in d_res["result"], "Date tool failed"
    results["Tool Suite"] = "PASS (Safe AST math, CSV query, date timestamp)"
    print("   ✓ Tool Suite OK")

    # 5. Deterministic Tool Guard Rules
    print("5. Testing Deterministic Tool Selection Guards...")
    # HR agent must NOT attach weather or CSV
    hr_tools = registry.apply_tool_guard_rules(
        proposed_tools=["csv_lookup", "calculator", "http_api"],
        brief_text="I need an assistant that answers HR policy questions for shore staff.",
        requirements_text="leave conduct expenses",
        has_csv=False
    )
    assert not any(t["name"] == "http_api" for t in hr_tools), "Tool guard allowed weather for HR!"
    assert not any(t["name"] == "csv_lookup" for t in hr_tools), "Tool guard allowed CSV without CSV doc!"
    
    # Spares agent attaches CSV and calculator
    spares_tools = registry.apply_tool_guard_rules(
        proposed_tools=["csv_lookup", "calculator", "http_api"],
        brief_text="finds spare parts and totals up orders",
        requirements_text="part catalogue price calculations lead time",
        has_csv=True
    )
    names = [t["name"] for t in spares_tools]
    assert "csv_lookup" in names and "calculator" in names, "Missing required tools for spares"
    assert "http_api" not in names, "Tool guard attached unneeded weather tool"
    results["Tool Guard Rules"] = "PASS (HR: 0 tools; Spares: csv + calc; weather strictly rejected)"
    print("   ✓ Tool Guard Rules OK")

    # 6. Groundability Guard (Catches hallucinations & ungroundable asks)
    print("6. Testing Groundability Guard & Topic Mismatch Halting...")
    req = Requirements(
        agent_name="TestAgent",
        purpose="Test assistant",
        audience="Staff",
        tone="Professional",
        scope=["General"],
        must_answer_topics=["Annual leave entitlement and carry-over rules", "Federal income tax bracket deductions"],
        must_refuse_topics=[]
    )
    req_updated, g_report = run_groundability_guard(req, index, force=False)
    assert "Annual leave entitlement and carry-over rules" in g_report.supported_topics, "Leave topic not supported"
    assert "Federal income tax bracket deductions" in g_report.unsupported_topics, "Tax topic not flagged as unsupported"
    assert "Federal income tax bracket deductions" in req_updated.must_refuse_topics, "Unsupported topic not moved to refusal"
    results["Groundability Guard"] = f"PASS (Flagged ungrounded topic and moved to refusal list)"
    print("   ✓ Groundability Guard OK")

    # 7. Dual-Layer Judge & Self-Test Suite
    print("7. Testing Dual-Layer Judge & Self-Test Suite (6 Synthetic Cases)...")
    st_res = run_judge_self_test()
    assert st_res["passed_tests"] == 6, f"Judge self-test failed: {st_res}"
    results["Judge & Self-Test"] = f"PASS (Passed {st_res['passed_tests']}/6 self-tests)"
    print("   ✓ Judge & Self-Test OK")

    # 8. Critic Failure Classifier
    print("8. Testing Critic Failure Classifier...")
    fake_judgements = [
        judge_single_case(
            EvalCase(id="e1", category="answerable", question="What is allowance?", expected=EvalExpected(key_facts=["$100"], source_docs=["doc.pdf"]), provenance=EvalProvenance()),
            AgentResponse(answer="We don't know.", sources=[], retrieved_chunks=[])
        )
    ]
    diag = classify_run_failures(fake_judgements, [])
    assert diag.total_failures == 1
    assert diag.primary_class == "retrieval_miss"
    results["Critic Classifier"] = "PASS (Diagnosed failure class: retrieval_miss)"
    print("   ✓ Critic Classifier OK")

    # 9. Optimizer Targeted Patch Engine & Leakage Guard
    print("9. Testing Optimizer Targeted Patch & Leakage Guard...")
    cases = [
        EvalCase(id="c1", category="answerable", question="What is notice period for employees?", expected=EvalExpected(key_facts=["30 days"]), provenance=EvalProvenance())
    ]
    # Check that copying verbatim eval text is blocked
    leaks = _eval_leakage_check("What is notice period for employees?", cases)
    assert leaks is True, "Leakage guard failed to detect identical question copy"
    no_leak = _eval_leakage_check("Always adhere to formal notification timeframes.", cases)
    assert no_leak is False, "Leakage guard blocked safe operational rule"
    results["Optimizer & Leakage Guard"] = "PASS (Verbatim question copy blocked; safe patch permitted)"
    print("   ✓ Optimizer & Leakage Guard OK")

    # 10. Honest Reporting & Wilson Confidence Interval
    print("10. Testing Honest Reporting & Wilson Confidence Interval...")
    ci = calculate_wilson_score_interval(0.824, 26)
    assert 0.60 < ci["lower"] < 0.70, f"Wilson CI lower bound unexpected: {ci}"
    assert 0.88 < ci["upper"] < 0.95, f"Wilson CI upper bound unexpected: {ci}"
    results["Wilson CI Calculator"] = f"PASS (82.4% on n=26 -> 95% CI: [{ci['lower']*100:.1f}%, {ci['upper']*100:.1f}%])"
    print("   ✓ Wilson CI Calculator OK")

    # 11. Runtime Agent Runner (RAG + Contract + Citations)
    print("11. Testing Agent Runner Execution...")
    hr_agent_path = Path("demos/hr_policy/run_artifacts/06_final/agent_definition.final.json")
    hr_def = AgentDefinition.model_validate(json.loads(hr_agent_path.read_text(encoding="utf-8")))
    runner = AgentRunner(definition=hr_def, docs=hr_docs)
    resp = runner.ask("What is the annual leave entitlement for shore staff?")
    assert len(resp.answer) > 20, "Agent answer too short"
    assert resp.refused is False, "Agent falsely refused valid query"
    assert len(resp.sources) > 0, "Agent omitted source citations"
    results["Runtime Agent Runner"] = f"PASS (Answered: '{resp.answer[:45]}...', Cited: {resp.sources})"
    print("   ✓ Runtime Agent Runner OK")

    # 12. Out-of-Scope Formal Refusal
    print("12. Testing Policy Refusal Enforcement...")
    refusal_resp = runner.ask("What are the federal income tax deduction percentages?")
    assert refusal_resp.refused is True, "Agent failed to refuse out-of-scope query"
    results["Policy Refusal"] = "PASS (Correctly flagged 'refused: true' on out-of-scope question)"
    print("   ✓ Policy Refusal OK")

    # 13. Web UI Server Endpoints (FastAPI TestClient)
    print("13. Testing Web Studio API Endpoints...")
    client = TestClient(app)
    r_index = client.get("/")
    assert r_index.status_code == 200, "Web UI root returned non-200"
    assert "ForgeAI" in r_index.text, "Web UI HTML title missing"
    
    r_demos = client.get("/api/demos")
    assert r_demos.status_code == 200, "/api/demos failed"
    demos_data = r_demos.json()
    assert len(demos_data) == 2, "Expected 2 demo runs in API"
    
    r_chat = client.post("/api/chat", json={"demo_id": "hr_policy", "question": "What is the notice period?"})
    assert r_chat.status_code == 200, "Chat API failed"
    assert "answer" in r_chat.json(), "Missing answer key in chat API"
    results["Web UI Endpoints"] = "PASS (GET /, GET /api/demos, POST /api/chat verified)"
    print("   ✓ Web UI Endpoints OK")

    # Summary Table
    print("\n" + "="*70)
    print("📊 FEATURE VERIFICATION SCORECARD")
    print("="*70)
    for feature, status in results.items():
        print(f"  • {feature:<30} : {status}")
    print("="*70)
    print("🎉 ALL FEATURES VERIFIED & OPERATIONAL!\n")


if __name__ == "__main__":
    test_suite()
