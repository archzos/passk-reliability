"""CLI for running pass^k evaluation, dashboard serving, and CI gating."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from passk_reliability.report.store import fetch_latest_report
from passk_reliability.runner import run_reliability


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="passk-reliability")
    sub = parser.add_subparsers(dest="command", required=True)

    run_parser = sub.add_parser("run")
    run_parser.add_argument("--config", default="config/reliability_config.json")
    run_parser.add_argument("--agent", default=None)
    run_parser.add_argument("--k", type=int, default=None)
    run_parser.add_argument("--task-suite", default=None)
    run_parser.add_argument("--output-db", default="report/results.duckdb")
    run_parser.add_argument("--dry-run", action="store_true")

    dash_parser = sub.add_parser("dashboard")
    dash_parser.add_argument("--db", default="report/results.duckdb")
    dash_parser.add_argument("--serve", action="store_true")

    gate_parser = sub.add_parser("ci-gate")
    gate_parser.add_argument("--db", default="report/results.duckdb")
    gate_parser.add_argument("--min-passk-rate", type=float, required=True)
    gate_parser.add_argument("--max-flakiness-index", type=float, required=True)

    return parser


def main() -> None:
    """Entrypoint for passk-reliability CLI."""
    args = _build_parser().parse_args()

    if args.command == "run":
        result, report, _ = run_reliability(
            config_path=args.config,
            output_db=args.output_db,
            agent_spec=args.agent,
            k=args.k,
            task_suite=args.task_suite,
            dry_run=bool(args.dry_run),
        )
        print(f"run_id={result.run_id} task_count={result.task_count} pass^k={result.pass_caret_rate:.4f}")
        if report:
            print(f"pass@1={report.pass_at_1_rate:.4f} flakiness={report.variance_profile.flakiness_index:.4f}")
        return

    if args.command == "dashboard":
        if args.serve:
            app_path = Path(__file__).parent / "report" / "dashboard.py"
            subprocess.run(["streamlit", "run", str(app_path), "--", "--db", args.db], check=True)
            return
        report = fetch_latest_report(args.db)
        print(report if report else "No report found.")
        return

    if args.command == "ci-gate":
        report = fetch_latest_report(args.db)
        if report is None:
            print("No report found.")
            sys.exit(2)
        passk = float(report["pass_caret_rate"])
        flakiness = float(report["variance_profile"]["flakiness_index"])

        failures = []
        if passk < args.min_passk_rate:
            failures.append(f"pass^k {passk:.4f} < min {args.min_passk_rate:.4f}")
        if flakiness > args.max_flakiness_index:
            failures.append(f"flakiness {flakiness:.4f} > max {args.max_flakiness_index:.4f}")

        if failures:
            for line in failures:
                print(f"FAIL: {line}")
            sys.exit(1)

        print(
            f"PASS: pass^k={passk:.4f} (min={args.min_passk_rate:.4f}), "
            f"flakiness={flakiness:.4f} (max={args.max_flakiness_index:.4f})"
        )


if __name__ == "__main__":
    main()
