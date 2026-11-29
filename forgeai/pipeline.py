"""ForgeAI End-to-End Orchestrator.
Runs the complete autonomous factory pipeline from brief + docs to tested, verified agent.
"""

import os
import json
import time
from pathlib import Path
from typing import Dict, Any, Optional, List

from .schemas import Requirements, AgentDefinition, EvalSet, Judgement, IterationLog, Scorecard, AgentResponse
from .ingest.loaders import load_directory, LoadedDocument
from .ingest.chunker import chunk_document, Chunk
from .ingest.index import HybridIndex
from .stages.intake import run_intake, render_requirements_markdown
from .stages.groundability import run_groundability_guard
from .stages.generator import run_generator
from .stages.evalgen import run_eval_generator
from .stages.judge import judge_single_case, run_judge_self_test
from .stages.critic import classify_run_failures
from .stages.optimizer import apply_targeted_patches
from .stages.report import generate_scorecard_and_report
from .runtime.agent_runner import AgentRunner
from .llm import set_run_log_file


class ForgeAIPipeline:
    def __init__(
        self,
        brief_path: Path,
        docs_dir: Path,
        output_dir: Path,
        mode: str = "auto",
        force: bool = False,
        model: str = "llama3:latest",
        max_iterations: int = 3,
        target_score: float = 0.90,
        status_callback: Optional[Any] = None
    ):
        self.brief_path = Path(brief_path)
        self.docs_dir = Path(docs_dir)
        self.output_dir = Path(output_dir)
        self.mode = mode
        self.force = force
        self.model = model
        self.max_iterations = max_iterations
        self.target_score = target_score
        self.status_callback = status_callback
        
        # Setup run directories matching build plan
        self.dirs = {
            "root": self.output_dir,
            "input": self.output_dir / "00_input",
            "intake": self.output_dir / "01_intake",
            "groundability": self.output_dir / "02_groundability",
            "agent": self.output_dir / "03_agent",
            "evals": self.output_dir / "04_evals",
            "iterations": self.output_dir / "05_iterations",
            "final": self.output_dir / "06_final"
        }
        for d in self.dirs.values():
            d.mkdir(parents=True, exist_ok=True)
            
        set_run_log_file(self.output_dir / "llm_calls.jsonl")

    def run(self) -> Dict[str, Any]:
        """Execute full pipeline end-to-end."""
        def emit(msg: str):
            print(msg)
            if self.status_callback:
                try:
                    self.status_callback(msg)
                except Exception:
                    pass

        emit(f"🚀 [ForgeAI] Initializing Autonomous Build Pipeline...")
        emit(f"   Brief: {self.brief_path}")
        emit(f"   Docs:  {self.docs_dir}")
        emit(f"   Mode:  {self.mode}")

        brief_text = self.brief_path.read_text(encoding="utf-8").strip()
        (self.dirs["input"] / "brief.txt").write_text(brief_text, encoding="utf-8")

        # 1. Ingest Documents
        emit(f"\n📂 [Stage 0] Loading documents...")
        docs = load_directory(self.docs_dir)
        manifest = [{"filename": d.filename, "type": d.doc_type, "summary": d.summary} for d in docs]
        (self.dirs["input"] / "docs_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        emit(f"   Loaded {len(docs)} document(s): {', '.join([d.filename for d in docs])}")

        # 2. Stage 1: Intake Interviewer
        emit(f"\n📋 [Stage 1] Running Intake Interviewer (≤5 clarifying questions)...")
        requirements = run_intake(brief=brief_text, docs=docs, mode=self.mode, model=self.model)
        (self.dirs["intake"] / "requirements.json").write_text(requirements.model_dump_json(indent=2), encoding="utf-8")
        (self.dirs["intake"] / "requirements.md").write_text(render_requirements_markdown(requirements), encoding="utf-8")
        (self.dirs["intake"] / "questions.json").write_text(
            json.dumps([c.model_dump() for c in requirements.clarifications], indent=2), encoding="utf-8"
        )
        emit(f"   Synthesized requirements for '{requirements.agent_name}' with {len(requirements.clarifications)} clarification(s).")

        # 3. Build Initial Index
        chunks: List[Chunk] = []
        for d in docs:
            chunks.extend(chunk_document(d, strategy="recursive", chunk_size=800, chunk_overlap=120))
        index = HybridIndex(collection_name="forgeai_build_index")
        index.build(chunks)

        # 4. Stage 2: Groundability Guard
        emit(f"\n🛡️ [Stage 2] Running Groundability Guard...")
        requirements, groundability = run_groundability_guard(
            requirements=requirements,
            index=index,
            force=self.force,
            model=self.model
        )
        (self.dirs["groundability"] / "groundability_report.json").write_text(groundability.model_dump_json(indent=2), encoding="utf-8")
        emit(f"   Groundability support rate: {groundability.overall_support_rate * 100:.1f}%")
        if groundability.unsupported_topics:
            emit(f"   ⚠️  Flagged unsupported topics moved to refusal: {', '.join(groundability.unsupported_topics)}")
        if groundability.halt_triggered:
            raise RuntimeError(f"Build halted by Groundability Guard: {groundability.halt_reason}")

        # 5. Stage 3: Agent Generator
        emit(f"\n🤖 [Stage 3] Generating declarative Agent Definition (v0)...")
        agent_def = run_generator(requirements=requirements, docs=docs, model=self.model)
        (self.dirs["agent"] / "agent_definition.v0.json").write_text(agent_def.model_dump_json(indent=2), encoding="utf-8")
        tools_list = [t.name for t in agent_def.tools] or ["None"]
        emit(f"   Agent v0 generated. Tools attached: {', '.join(tools_list)}")

        # 6. Stage 4: Eval Generator
        emit(f"\n🧪 [Stage 4] Generating test evaluation suite (≥20 cases across 4 categories)...")
        eval_set = run_eval_generator(requirements=requirements, chunks=chunks, index=index, model=self.model)
        (self.dirs["evals"] / "eval_set.json").write_text(eval_set.model_dump_json(indent=2), encoding="utf-8")
        (self.dirs["evals"] / "generation_log.json").write_text(json.dumps(eval_set.generation_log, indent=2), encoding="utf-8")
        emit(f"   Generated {eval_set.total_cases} test cases: {eval_set.categories_breakdown}")

        # 7. Stages 5 & 6: Iteration 0 Evaluation and Critic-Optimizer Loop
        emit(f"\n⚖️ [Stage 5 & 6] Executing Critic–Optimizer Evaluation Loop (Max {self.max_iterations} iterations)...")
        iteration_logs: List[IterationLog] = []
        best_agent_def = agent_def
        best_score = 0.0
        current_def = agent_def

        # Judge Self-Test
        print("   Running Judge Self-Test suite (6 synthetic cases)...")
        judge_selftest = run_judge_self_test(judge_model=self.model)
        (self.output_dir / "judge_selftest.json").write_text(json.dumps(judge_selftest, indent=2), encoding="utf-8")
        print(f"   Judge Self-Test: {judge_selftest['passed_tests']}/{judge_selftest['total_tests']} passed.")

        for iter_num in range(self.max_iterations + 1):
            iter_dir = self.dirs["iterations"] / f"iter_{iter_num}"
            iter_dir.mkdir(parents=True, exist_ok=True)
            print(f"\n   --- Iteration {iter_num} ({current_def.version}) ---")

            # Run all eval cases with runner
            runner = AgentRunner(definition=current_def, docs=docs)
            results: List[Dict[str, Any]] = []
            judgements: List[Judgement] = []

            for case in eval_set.cases:
                resp = runner.ask(case.question)
                j = judge_single_case(case, resp, judge_model=self.model)
                judgements.append(j)
                results.append({
                    "case_id": case.id,
                    "question": case.question,
                    "response": resp.model_dump(),
                    "judgement": j.model_dump()
                })

            (iter_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
            (iter_dir / "judgements.json").write_text(json.dumps([j.model_dump() for j in judgements], indent=2), encoding="utf-8")

            passed = sum(1 for j in judgements if j.final_pass)
            score = round(passed / max(1, len(judgements)), 3)
            print(f"   Iteration {iter_num} Score: {score * 100:.1f}% ({passed}/{len(judgements)} passed)")

            if iter_num == 0:
                best_score = score
                best_agent_def = current_def
                iter_log = IterationLog(
                    iteration=0,
                    agent_version=current_def.version,
                    score_before=score,
                    score_after=score,
                    category_scores={},
                    failures_addressed=[],
                    changes=[]
                )
                iteration_logs.append(iter_log)
                (iter_dir / "iteration_log.json").write_text(iter_log.model_dump_json(indent=2), encoding="utf-8")

                if score >= self.target_score or passed == len(judgements):
                    print("   Target accuracy reached on initial iteration!")
                    break
            else:
                prev_score = iteration_logs[-1].score_after
                rolled_back = False
                if score < prev_score - 0.04:
                    print(f"   ⚠️ Regression detected: score dropped from {prev_score*100:.1f}% to {score*100:.1f}%. Rolling back!")
                    current_def = best_agent_def
                    rolled_back = True
                else:
                    if score >= best_score:
                        best_score = score
                        best_agent_def = current_def

                iter_log = IterationLog(
                    iteration=iter_num,
                    agent_version=current_def.version,
                    score_before=prev_score,
                    score_after=score,
                    category_scores={},
                    failures_addressed=[],
                    changes=changes_applied,
                    rolled_back=rolled_back,
                    rollback_reason="Score regression" if rolled_back else None
                )
                iteration_logs.append(iter_log)
                (iter_dir / "iteration_log.json").write_text(iter_log.model_dump_json(indent=2), encoding="utf-8")

                if score >= self.target_score or passed == len(judgements) or iter_num == self.max_iterations:
                    break

            # Diagnose failures and apply targeted patches for next iteration
            diagnostic = classify_run_failures(judgements, eval_set.cases)
            (iter_dir / "failure_classes.json").write_text(
                json.dumps({k: len(v) for k, v in diagnostic.failure_classes.items()}, indent=2), encoding="utf-8"
            )
            print(f"   Critic Diagnostic: primary failure class = '{diagnostic.primary_class}' ({diagnostic.total_failures} failures)")

            patched_def, changes_applied = apply_targeted_patches(
                agent_def=current_def,
                diagnostic=diagnostic,
                cases=eval_set.cases,
                iteration=iter_num + 1,
                model=self.model
            )
            (self.dirs["agent"] / f"agent_definition.v{iter_num + 1}.json").write_text(
                patched_def.model_dump_json(indent=2), encoding="utf-8"
            )
            (iter_dir / "change_log.json").write_text(
                json.dumps([c.model_dump() for c in changes_applied], indent=2), encoding="utf-8"
            )
            current_def = patched_def
            (self.dirs["agent"] / f"agent_definition.v{iter_num + 1}.json").write_text(
                patched_def.model_dump_json(indent=2), encoding="utf-8"
            )
            (iter_dir / "change_log.json").write_text(
                json.dumps([c.model_dump() for c in changes_applied], indent=2), encoding="utf-8"
            )
            current_def = patched_def

        # 8. Stage 7: Final Reporting & Artifacts
        emit(f"\n📊 [Stage 7] Generating Honest Quality Report & Scorecard...")
        (self.dirs["final"] / "agent_definition.final.json").write_text(
            best_agent_def.model_dump_json(indent=2), encoding="utf-8"
        )
        scorecard, report_md = generate_scorecard_and_report(
            agent_name=requirements.agent_name,
            requirements=requirements,
            groundability=groundability,
            agent_def=best_agent_def,
            iteration_logs=iteration_logs,
            final_judgements=judgements,
            judge_selftest=judge_selftest
        )
        (self.dirs["final"] / "scorecard.json").write_text(scorecard.model_dump_json(indent=2), encoding="utf-8")
        (self.dirs["final"] / "report.md").write_text(report_md, encoding="utf-8")
        emit(f"   Final pass rate: {scorecard.final_pass_rate * 100:.1f}%")
        emit(f"   Report written to: {self.dirs['final'] / 'report.md'}")
        emit(f"✨ [ForgeAI] Build Complete!")

        return {
            "agent_definition": best_agent_def,
            "scorecard": scorecard,
            "report_path": self.dirs["final"] / "report.md",
            "eval_set": eval_set
        }
