"""DuckDB persistence for reliability runs, task runs, and trial traces."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from passk_reliability.models import ReliabilityReport, TaskRun


def initialize_db(db_path: str) -> None:
    """Create report schema if it does not exist."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS runs (
                run_id TEXT PRIMARY KEY,
                created_at TIMESTAMP NOT NULL,
                k INTEGER NOT NULL,
                task_count INTEGER NOT NULL,
                pass_at_1_rate DOUBLE NOT NULL,
                pass_caret_rate DOUBLE NOT NULL,
                variance_json TEXT NOT NULL,
                policy_violation_rate DOUBLE NOT NULL,
                pass_caret_curve_json TEXT NOT NULL,
                error_accrual_curve_json TEXT NOT NULL,
                total_cost_usd DOUBLE NOT NULL DEFAULT 0.0,
                cost_per_reliable_task_usd DOUBLE NOT NULL DEFAULT 0.0
            )
            """
        )
        conn.execute("ALTER TABLE runs ADD COLUMN IF NOT EXISTS total_cost_usd DOUBLE DEFAULT 0.0")
        conn.execute("ALTER TABLE runs ADD COLUMN IF NOT EXISTS cost_per_reliable_task_usd DOUBLE DEFAULT 0.0")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS task_runs (
                run_id TEXT NOT NULL,
                task_id TEXT NOT NULL,
                domain TEXT NOT NULL,
                success_rate DOUBLE NOT NULL,
                pass_caret INTEGER NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS trials (
                run_id TEXT NOT NULL,
                task_id TEXT NOT NULL,
                trial_index INTEGER NOT NULL,
                success BOOLEAN NOT NULL,
                response_text TEXT NOT NULL,
                tool_calls_json TEXT NOT NULL,
                on_policy_json TEXT NOT NULL,
                policy_violations_json TEXT NOT NULL
            )
            """
        )


def write_report(*, db_path: str, report: ReliabilityReport, task_runs: list[TaskRun]) -> None:
    """Persist aggregated report and underlying task/trial rows."""
    initialize_db(db_path)
    with duckdb.connect(db_path) as conn:
        conn.execute("DELETE FROM trials WHERE run_id = ?", [report.run_id])
        conn.execute("DELETE FROM task_runs WHERE run_id = ?", [report.run_id])
        conn.execute("DELETE FROM runs WHERE run_id = ?", [report.run_id])

        conn.execute(
            "INSERT INTO runs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                report.run_id,
                datetime.now(UTC).replace(tzinfo=None),
                report.k,
                report.task_count,
                report.pass_at_1_rate,
                report.pass_caret_rate,
                json.dumps(asdict(report.variance_profile)),
                report.policy_violation_rate,
                json.dumps(report.pass_caret_curve),
                json.dumps([asdict(point) for point in report.error_accrual_curve]),
                report.total_cost_usd,
                report.cost_per_reliable_task_usd,
            ],
        )

        task_rows = []
        trial_rows = []
        for task_run in task_runs:
            successes = sum(1 for trial in task_run.trials[: report.k] if trial.success)
            success_rate = successes / report.k if report.k else 0.0
            pass_caret = int(all(trial.success for trial in task_run.trials[: report.k]))
            task_rows.append([
                report.run_id,
                task_run.task.task_id,
                task_run.task.domain,
                success_rate,
                pass_caret,
            ])
            for trial in task_run.trials[: report.k]:
                trial_rows.append([
                    report.run_id,
                    trial.task_id,
                    trial.trial_index,
                    trial.success,
                    trial.response_text,
                    json.dumps(trial.tool_calls),
                    json.dumps(trial.on_policy_by_turn),
                    json.dumps(trial.policy_violations),
                ])

        if task_rows:
            conn.executemany("INSERT INTO task_runs VALUES (?, ?, ?, ?, ?)", task_rows)
        if trial_rows:
            conn.executemany("INSERT INTO trials VALUES (?, ?, ?, ?, ?, ?, ?, ?)", trial_rows)


def fetch_latest_report(db_path: str) -> dict[str, object] | None:
    """Fetch the latest run payload for CI gate and dashboard."""
    initialize_db(db_path)
    with duckdb.connect(db_path) as conn:
        run = conn.execute(
            """
            SELECT run_id, k, task_count, pass_at_1_rate, pass_caret_rate,
                   variance_json, policy_violation_rate,
                   pass_caret_curve_json, error_accrual_curve_json,
                   total_cost_usd, cost_per_reliable_task_usd
            FROM runs
            ORDER BY created_at DESC
            LIMIT 1
            """
        ).fetchone()

    if run is None:
        return None

    return {
        "run_id": run[0],
        "k": run[1],
        "task_count": run[2],
        "pass_at_1_rate": run[3],
        "pass_caret_rate": run[4],
        "variance_profile": json.loads(run[5]),
        "policy_violation_rate": run[6],
        "pass_caret_curve": {int(k): v for k, v in json.loads(run[7]).items()},
        "error_accrual_curve": json.loads(run[8]),
        "total_cost_usd": run[9],
        "cost_per_reliable_task_usd": run[10],
    }
