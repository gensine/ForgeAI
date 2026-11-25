"""Stage 7: Honest Reporting (Requirement 7).
Produces scorecard.json and report.md.
Calculates Wilson 95% confidence intervals, checks for suspiciously high scores (>=98%),
and provides transparent diagnostics of remaining failures.
"""

import math
from typing import List, Dict, Any, Tuple
from ..schemas import Scorecard, IterationLog, Judgement, AgentDefinition, Requirements, GroundabilityReport


def calculate_wilson_score_interval(p: float, n: int, z: float = 1.96) -> Dict[str, float]:
    """Calculate Wilson score 95% confidence interval for a binomial proportion."""
    if n <= 0:
        return {"lower": 0.0, "upper": 0.0}
    denominator = 1.0 + (z**2) / n
    center = (p + (z**2) / (2 * n)) / denominator
    half_width = (z * math.sqrt((p * (1 - p) / n) + (z**2) / (4 * (n**2)))) / denominator
    return {
        "lower": round(max(0.0, center - half_width), 3),
        "upper": round(min(1.0, center + half_width), 3)
    }


def generate_scorecard_and_report(
    agent_name: str,
    requirements: Requirements,
    groundability: GroundabilityReport,
    agent_def: AgentDefinition,
    iteration_logs: List[IterationLog],
    final_judgements: List[Judgement],
    judge_selftest: Dict[str, Any]
) -> Tuple[Scorecard, str]:
    """Generate both machine-readable scorecard.json and comprehensive report.md."""
    total_cases = len(final_judgements)
    passed_cases = sum(1 for j in final_judgements if j.final_pass)
    final_pass_rate = round(passed_cases / max(1, total_cases), 3)
    initial_pass_rate = iteration_logs[0].score_before if iteration_logs else final_pass_rate

    # Per-category pass rates
    cat_counts: Dict[str, int] = {}
    cat_passes: Dict[str, int] = {}
    for j in final_judgements:
        cat_counts[j.category] = cat_counts.get(j.category, 0) + 1
        if j.final_pass:
            cat_passes[j.category] = cat_passes.get(j.category, 0) + 1

    per_category_rates = {
        cat: round(cat_passes.get(cat, 0) / count, 3)
        for cat, count in cat_counts.items()
    }

    # Metric averages
    avg_fact_recall = round(sum(j.deterministic.fact_recall for j in final_judgements) / max(1, total_cases), 3)
    avg_grounding = round(sum(j.deterministic.grounding_support for j in final_judgements) / max(1, total_cases), 3)
    avg_refusal_acc = round(sum(1 for j in final_judgements if j.refusal_correct) / max(1, total_cases), 3)

    wilson_ci = calculate_wilson_score_interval(final_pass_rate, total_cases)

    # Remaining failures diagnostic
    remaining_failures = []
    for j in final_judgements:
        if not j.final_pass:
            remaining_failures.append({
                "case_id": j.case_id,
                "category": j.category,
                "failure_class": j.failure_class,
                "rationale": j.rationale,
                "suggested_human_action": (
                    "Add explicit policy clause to documents." if j.failure_class == "retrieval_miss"
                    else "Refine document formatting or add domain synonym."
                )
            })

    # Suspicion Flag & Verdict
    suspicion_flag = (final_pass_rate >= 0.98)
    if final_pass_rate >= 0.85 and not suspicion_flag:
        verdict = "ready"
    elif final_pass_rate >= 0.65:
        verdict = "ready_with_caveats"
    else:
        verdict = "not_ready"

    scorecard = Scorecard(
        agent_name=agent_name,
        iterations_run=len(iteration_logs),
        initial_pass_rate=initial_pass_rate,
        final_pass_rate=final_pass_rate,
        wilson_ci_95=wilson_ci,
        per_category_pass_rates=per_category_rates,
        metric_averages={
            "fact_recall": avg_fact_recall,
            "grounding_support": avg_grounding,
            "refusal_accuracy": avg_refusal_acc
        },
        remaining_failures=remaining_failures,
        suspicion_flag=suspicion_flag,
        verdict=verdict
    )

    # Markdown Report Generation
    report_lines = [
        f"# ForgeAI Honest Quality & Verification Report",
        f"**Agent Target:** `{agent_name}`  ",
        f"**Pipeline Verdict:** `{verdict.upper()}`  ",
        f"**Final Evaluated Pass Rate:** `{final_pass_rate * 100:.1f}%` (95% CI: [{wilson_ci['lower']*100:.1f}%, {wilson_ci['upper']*100:.1f}%])  ",
        "",
        "---",
        "",
        "## 1. Executive Summary & Brief Requirements",
        f"- **Purpose:** {requirements.purpose}",
        f"- **Audience:** {requirements.audience}",
        f"- **Tone:** {requirements.tone}",
        f"- **Scope Items ({len(requirements.scope)}):** {', '.join(requirements.scope)}",
        f"- **Must-Answer Topics ({len(requirements.must_answer_topics)}):** {', '.join(requirements.must_answer_topics)}",
        f"- **Must-Refuse Topics ({len(requirements.must_refuse_topics)}):** {', '.join(requirements.must_refuse_topics)}",
        "",
        "## 2. Groundability Guard Findings",
        f"- **Overall Support Rate:** {groundability.overall_support_rate * 100:.1f}%",
        f"- **Supported Topics:** {len(groundability.supported_topics)}",
        f"- **Partial Topics:** {len(groundability.partial_topics)}",
        f"- **Unsupported Topics (moved to refusal):** {len(groundability.unsupported_topics)}",
    ]

    if groundability.unsupported_topics:
        report_lines.append("\n> [!WARNING] Groundability Guard flagged ungroundable asks in brief:")
        for ut in groundability.unsupported_topics:
            report_lines.append(f"> - `{ut}`: Missing from documents; moved to strict refusal policy.")

    report_lines.extend([
        "",
        "## 3. Declarative Agent Architecture & Tool Selection",
        f"- **Agent Version:** `{agent_def.version}`",
        f"- **Chunking:** strategy=`{agent_def.chunking.strategy}`, size={agent_def.chunking.chunk_size}, overlap={agent_def.chunking.chunk_overlap}",
        f"- **Retrieval:** mode=`{agent_def.retrieval.mode}`, top_k={agent_def.retrieval.top_k}, threshold={agent_def.retrieval.score_threshold}",
        "- **Attached Tools (with Guard Audit):**",
    ])

    if agent_def.tools:
        for t in agent_def.tools:
            report_lines.append(f"  - `✓ {t.name}`: {t.reason}")
    else:
        report_lines.append("  - *No external tools attached (strictly verified prose assistant).*")

    report_lines.extend([
        "",
        "## 4. Critic–Optimizer Iteration Log",
        "| Iteration | Agent Version | Score Before | Score After | Changes Applied | Status |",
        "|---|---|---|---|---|---|"
    ])

    for it in iteration_logs:
        status_str = "Rolled Back" if it.rolled_back else "Accepted"
        changes_str = f"{len(it.changes)} patch(es)" if it.changes else "Initial run"
        report_lines.append(
            f"| {it.iteration} | {it.agent_version} | {it.score_before * 100:.1f}% | {it.score_after * 100:.1f}% | {changes_str} | {status_str} |"
        )

    report_lines.extend([
        "",
        "## 5. Performance Scorecard & Category Breakdown",
        f"- **Overall Accuracy:** {final_pass_rate * 100:.1f}%",
        f"- **Average Fact Recall:** {avg_fact_recall * 100:.1f}%",
        f"- **Grounding Support Rate:** {avg_grounding * 100:.1f}%",
        f"- **Refusal Accuracy:** {avg_refusal_acc * 100:.1f}%",
        "",
        "| Category | Total Cases | Passed Cases | Pass Rate |",
        "|---|---|---|---|"
    ])

    for cat, count in cat_counts.items():
        passes = cat_passes.get(cat, 0)
        rate = per_category_rates.get(cat, 0.0)
        report_lines.append(f"| `{cat}` | {count} | {passes} | {rate * 100:.1f}% |")

    report_lines.extend([
        "",
        "## 6. Transparent Failure Analysis (What Still Fails and Why)",
    ])

    if remaining_failures:
        report_lines.append(f"The factory identified {len(remaining_failures)} remaining failure(s):")
        for rf in remaining_failures:
            report_lines.append(
                f"- **Case `{rf['case_id']}` ({rf['category']})**: Failure Class `{rf['failure_class']}`\n"
                f"  - *Diagnosis:* {rf['rationale']}\n"
                f"  - *Recommended Human Action:* {rf['suggested_human_action']}"
            )
    else:
        report_lines.append("No active failures recorded in this test set run.")

    if suspicion_flag:
        report_lines.append(
            "\n> [!CAUTION] Suspiciously High Score (>=98%): "
            "A score of 100% or near-100% is statistically suspect. "
            "Evaluate against additional external human-authored edge cases to avoid synthetic eval bias."
        )

    report_lines.extend([
        "",
        "## 7. Methodological Caveats & Bias Defenses",
        "- **Synthetic Eval Generation Bias:** The test set was generated from the same documents. While quality controls (verbatim check, leak test, deduplication) mitigate bias, real-world user queries may exhibit phrasing drift.",
        f"- **Judge Self-Test Result:** Passed {judge_selftest.get('passed_tests', 0)}/{judge_selftest.get('total_tests', 6)} self-tests (accuracy: {judge_selftest.get('pass_rate', 0)*100:.1f}%).",
        "- **Verbosity Defense:** Pointwise checklist scoring prevents favoring longer answers over concise factual answers.",
        "- **Position & Self-Preference:** Deterministic checks dominate scoring; LLM judge uses strict JSON schemas."
    ])

    return scorecard, "\n".join(report_lines)
