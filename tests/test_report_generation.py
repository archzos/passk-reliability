from pathlib import Path

from passk_reliability.report.store import fetch_latest_report, write_report
from passk_reliability.runner import run_reliability


def test_runner_and_store_end_to_end(tmp_path: Path) -> None:
    config_path = tmp_path / "cfg.json"
    suite_path = Path(__file__).resolve().parents[1] / "examples" / "generic_task_suite.yaml"
    script_path = Path(__file__).resolve().parents[1] / "examples" / "run_custom_agent.py"

    config_path.write_text(
        """
        {
          "k": 8,
          "agent": {"spec": "generic:REPLACE_SCRIPT"},
          "task_suite": "REPLACE_SUITE",
          "report": {"output_db": "report/results.duckdb"}
        }
        """.replace("REPLACE_SCRIPT", str(script_path)).replace("REPLACE_SUITE", str(suite_path)),
        encoding="utf-8",
    )

    output_db = tmp_path / "results.duckdb"
    result, report, task_runs = run_reliability(
        config_path=str(config_path),
        output_db=str(output_db),
        dry_run=False,
    )

    assert report is not None
    assert result.task_count > 0
    assert output_db.exists()

    latest = fetch_latest_report(str(output_db))
    assert latest is not None
    assert "pass_caret_rate" in latest
    assert int(latest["k"]) == 8
    assert "total_cost_usd" in latest
    assert "cost_per_reliable_task_usd" in latest
