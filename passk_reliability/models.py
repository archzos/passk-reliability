"""Data models for repeated-trial reliability evaluation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class TaskDefinition:
    """Domain-agnostic task specification loaded from task suites."""

    task_id: str
    domain: str
    prompt: str
    success_criteria: dict[str, Any] = field(default_factory=dict)
    policy_constraints: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class TrialResult:
    """One execution trace for one task under one trial index."""

    task_id: str
    trial_index: int
    success: bool
    response_text: str
    tool_calls: list[str] = field(default_factory=list)
    on_policy_by_turn: list[bool] = field(default_factory=list)
    policy_violations: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class TaskRun:
    """Repeated trials for a single task."""

    task: TaskDefinition
    trials: list[TrialResult]


@dataclass(slots=True)
class VarianceProfile:
    """Variance statistics across per-task success rates."""

    mean_success_rate: float
    stddev_success_rate: float
    flakiness_index: float


@dataclass(slots=True)
class ErrorAccrualPoint:
    """Single point in error-accrual curve at turn index N."""

    turn_index: int
    p_still_on_policy: float
    sample_size: int


@dataclass(slots=True)
class ReliabilityReport:
    """Aggregated reliability report for a full benchmark run."""

    run_id: str
    k: int
    task_count: int
    pass_at_1_rate: float
    pass_caret_curve: dict[int, float]
    pass_caret_rate: float
    variance_profile: VarianceProfile
    error_accrual_curve: list[ErrorAccrualPoint]
    policy_violation_rate: float
    total_cost_usd: float = 0.0
    cost_per_reliable_task_usd: float = 0.0
