"""Stage 6: Critic Failure Classifier (Requirement 6).
Analyzes judged eval runs and groups failures into actionable diagnostic classes.
"""

from typing import List, Dict, Any
from ..schemas import Judgement, EvalCase


class CriticDiagnostic:
    def __init__(self, failure_classes: Dict[str, List[Judgement]], primary_class: str, total_failures: int):
        self.failure_classes = failure_classes
        self.primary_class = primary_class
        self.total_failures = total_failures


def classify_run_failures(judgements: List[Judgement], cases: List[EvalCase]) -> CriticDiagnostic:
    """Group all failing cases into targeted failure classes."""
    case_map = {c.id: c for c in cases}
    grouped: Dict[str, List[Judgement]] = {
        "retrieval_miss": [],
        "prompt_defect": [],
        "hallucination": [],
        "wrong_refusal": []
    }

    for j in judgements:
        if not j.final_pass:
            fclass = j.failure_class or "prompt_defect"
            if fclass not in grouped:
                grouped[fclass] = []
            grouped[fclass].append(j)

    total_failures = sum(len(v) for v in grouped.values())
    
    # Identify largest failure class to target first
    primary_class = "prompt_defect"
    max_count = -1
    for fc, flist in grouped.items():
        if len(flist) > max_count:
            max_count = len(flist)
            primary_class = fc

    return CriticDiagnostic(
        failure_classes=grouped,
        primary_class=primary_class,
        total_failures=total_failures
    )
