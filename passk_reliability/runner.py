"""Orchestrates k repeated trials per task and builds reliability report outputs."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from pathlib import Path

from passk_reliability.adapters import GenericAgentAdapter, LangGraphAdapter, MCPAdapter
from passk_reliability.adapters.base import AgentAdapter
from passk_reliability.metrics import (
    cost_per_reliable_task,
    compute_error_accrual_curve,
    compute_variance_profile,
    pass_at_1_rate,
    pass_caret_curve,
    pass_caret_rate,
    total_trial_cost,
    validate_pass_caret_sanity,
)
from passk_reliability.models import ReliabilityReport, TaskRun
from passk_reliability.policy_check import compute_policy_violation_rate
from passk_reliability.report.store import write_report
from passk_reliability.tasks.task_loader import load_task_suite


@dataclass(slots=True)
class RunnerResult:
    """Top-level runner return payload for CLI rendering."""

    run_id: str
    task_count: int
    pass_caret_rate: float


def _load_config(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _build_adapter(agent_spec: str) -> AgentAdapter:
    try:
        adapter_name, adapter_target = agent_spec.split(":", 1)
    except ValueError as exc:
        raise ValueError("agent spec must be '<adapter>:<target>'") from exc

    kind = adapter_name.strip().lower()
    target = adapter_target.strip()

    if kind == "generic":
        return GenericAgentAdapter(target)
    if kind == "langgraph":
        return LangGraphAdapter(target)
    if kind == "mcp":
        return MCPAdapter(target)

    raise ValueError(f"Unsupported adapter: {kind}")


def run_reliability(
    *,
    config_path: str,
    output_db: str,
    agent_spec: str | None = None,
    k: int | None = None,
    task_suite: str | None = None,
    dry_run: bool = False,
) -> tuple[RunnerResult, ReliabilityReport | None, list[TaskRun]]:
    """Run reliability benchmark pipeline and persist report artifacts."""
    cfg = _load_config(config_path)
    k_value = int(k if k is not None else cfg.get("k", 8))
    resolved_agent = agent_spec or cfg.get("agent", {}).get("spec", "generic:./examples/run_custom_agent.py")
    resolved_suite = task_suite or cfg.get("task_suite", "./examples/generic_task_suite.yaml")

    tasks = load_task_suite(resolved_suite)
    if dry_run:
        _ = _build_adapter(resolved_agent)
        return RunnerResult(run_id="dry-run", task_count=len(tasks), pass_caret_rate=0.0), None, []

    adapter = _build_adapter(resolved_agent)
    task_runs: list[TaskRun] = []

    for task in tasks:
        trials = []
        for trial_index in range(1, k_value + 1):
            trials.append(adapter.run_task(task, trial_index))
        task_runs.append(TaskRun(task=task, trials=trials))

    validate_pass_caret_sanity(task_runs, k_value)

    curve = pass_caret_curve(task_runs, k_value)
    variance = compute_variance_profile(task_runs, k_value)
    error_curve = compute_error_accrual_curve(task_runs, k_value)
    policy_rate = compute_policy_violation_rate(task_runs, k_value)

    run_id = str(uuid.uuid4())
    report = ReliabilityReport(
        run_id=run_id,
        k=k_value,
        task_count=len(task_runs),
        pass_at_1_rate=pass_at_1_rate(task_runs),
        pass_caret_curve=curve,
        pass_caret_rate=pass_caret_rate(task_runs, k_value),
        variance_profile=variance,
        error_accrual_curve=error_curve,
        policy_violation_rate=policy_rate,
        total_cost_usd=total_trial_cost(task_runs, k_value),
        cost_per_reliable_task_usd=cost_per_reliable_task(task_runs, k_value),
    )

    write_report(db_path=output_db, report=report, task_runs=task_runs)
    return RunnerResult(run_id=run_id, task_count=len(task_runs), pass_caret_rate=report.pass_caret_rate), report, task_runs
