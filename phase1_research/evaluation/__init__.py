"""Evaluation package for Phase 1 Research."""
from phase1_research.evaluation.evaluate import (
    run_evaluation,
    student_t_two_tailed_p,
    compute_paired_statistics,
    compute_roi_metrics,
    compute_macro_statistics,
)

__all__ = [
    "run_evaluation",
    "student_t_two_tailed_p",
    "compute_paired_statistics",
    "compute_roi_metrics",
    "compute_macro_statistics",
]
