"""Independent policy-adherence scoring separate from task success."""

from __future__ import annotations

from passk_reliability.models import TaskRun


def compute_policy_violation_rate(task_runs: list[TaskRun], k: int) -> float:
    """Compute fraction of trials with any policy violation."""
    total = 0
    violations = 0
    for task_run in task_runs:
        for trial in task_run.trials[:k]:
            total += 1
            if trial.policy_violations:
                violations += 1
    return (violations / total) if total else 0.0
