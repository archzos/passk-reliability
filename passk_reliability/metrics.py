"""Strict pass^k and reliability statistics computation engine."""

from __future__ import annotations

import math

from passk_reliability.models import ErrorAccrualPoint, TaskRun, VarianceProfile


def task_pass_caret(task_run: TaskRun, k: int) -> int:
    """Return 1 only if all first-k trials succeed, else 0."""
    if k <= 0:
        raise ValueError("k must be > 0")
    if len(task_run.trials) < k:
        raise ValueError("task has fewer than k trials")
    return int(all(trial.success for trial in task_run.trials[:k]))


def task_pass_at_1(task_run: TaskRun) -> int:
    """Return first-trial success indicator for pass@1 baseline."""
    if not task_run.trials:
        return 0
    return int(task_run.trials[0].success)


def pass_caret_rate(task_runs: list[TaskRun], k: int) -> float:
    """Aggregate pass^k across tasks."""
    if not task_runs:
        return 0.0
    return sum(task_pass_caret(task_run, k) for task_run in task_runs) / len(task_runs)


def pass_at_1_rate(task_runs: list[TaskRun]) -> float:
    """Aggregate pass@1 across tasks."""
    if not task_runs:
        return 0.0
    return sum(task_pass_at_1(task_run) for task_run in task_runs) / len(task_runs)


def pass_caret_curve(task_runs: list[TaskRun], max_k: int) -> dict[int, float]:
    """Compute pass^1..k curve for strict multiplicative reliability."""
    if max_k <= 0:
        raise ValueError("max_k must be > 0")
    curve: dict[int, float] = {}
    for k in range(1, max_k + 1):
        curve[k] = pass_caret_rate(task_runs, k)
    return curve


def compute_variance_profile(task_runs: list[TaskRun], k: int) -> VarianceProfile:
    """Compute mean, stddev and flakiness index from per-task success rates."""
    if not task_runs:
        return VarianceProfile(0.0, 0.0, 0.0)

    rates: list[float] = []
    for task_run in task_runs:
        if len(task_run.trials) < k:
            raise ValueError("task has fewer than k trials")
        successes = sum(1 for trial in task_run.trials[:k] if trial.success)
        rates.append(successes / k)

    mean_rate = sum(rates) / len(rates)
    variance = sum((rate - mean_rate) ** 2 for rate in rates) / len(rates)
    stddev = math.sqrt(variance)
    flaky = sum(1 for rate in rates if 0.0 < rate < 1.0) / len(rates)

    return VarianceProfile(
        mean_success_rate=mean_rate,
        stddev_success_rate=stddev,
        flakiness_index=flaky,
    )


def compute_error_accrual_curve(task_runs: list[TaskRun], k: int) -> list[ErrorAccrualPoint]:
    """Compute P(still on-policy | turn N) across all trials."""
    trials = [trial for task_run in task_runs for trial in task_run.trials[:k]]
    if not trials:
        return []

    max_turns = max((len(trial.on_policy_by_turn) for trial in trials), default=0)
    curve: list[ErrorAccrualPoint] = []

    for turn in range(1, max_turns + 1):
        eligible = [trial for trial in trials if len(trial.on_policy_by_turn) >= turn]
        if not eligible:
            continue
        still_on_policy = sum(1 for trial in eligible if trial.on_policy_by_turn[turn - 1])
        curve.append(
            ErrorAccrualPoint(
                turn_index=turn,
                p_still_on_policy=still_on_policy / len(eligible),
                sample_size=len(eligible),
            )
        )

    return curve


def validate_pass_caret_sanity(task_runs: list[TaskRun], k: int) -> None:
    """Enforce pass^k <= pass@1 as an invariant sanity check."""
    if pass_caret_rate(task_runs, k) > pass_at_1_rate(task_runs):
        raise AssertionError("Sanity check failed: pass^k exceeded pass@1")


def total_trial_cost(task_runs: list[TaskRun], k: int) -> float:
    """Sum trial-level cost metadata across first-k trials."""
    total = 0.0
    for task_run in task_runs:
        for trial in task_run.trials[:k]:
            value = trial.metadata.get("cost_usd")
            if value is None:
                continue
            try:
                total += float(value)
            except (TypeError, ValueError):
                continue
    return total


def cost_per_reliable_task(task_runs: list[TaskRun], k: int) -> float:
    """Compute total cost divided by count of strict pass^k tasks."""
    reliable_tasks = sum(task_pass_caret(task_run, k) for task_run in task_runs)
    if reliable_tasks == 0:
        return 0.0
    return total_trial_cost(task_runs, k) / reliable_tasks
