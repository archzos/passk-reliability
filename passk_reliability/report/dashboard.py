"""Streamlit + Plotly dashboard for pass^k reliability visualization."""

from __future__ import annotations

import argparse

import plotly.graph_objects as go
import streamlit as st

from passk_reliability.report.store import fetch_latest_report


def render(db_path: str) -> None:
    """Render pass^k curve, variance profile, and error-accrual chart."""
    st.set_page_config(page_title="passk-reliability", layout="wide")
    st.title("passk-reliability dashboard")

    report = fetch_latest_report(db_path)
    if report is None:
        st.info("No runs found. Execute `passk-reliability run` first.")
        return

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("pass@1", f"{report['pass_at_1_rate']:.3f}")
    col2.metric("pass^k", f"{report['pass_caret_rate']:.3f}")
    col3.metric("policy violation rate", f"{report['policy_violation_rate']:.3f}")
    col4.metric("total cost (USD)", f"{report['total_cost_usd']:.4f}")
    col5.metric("cost / reliable task (USD)", f"{report['cost_per_reliable_task_usd']:.4f}")

    curve = report["pass_caret_curve"]
    curve_fig = go.Figure()
    curve_fig.add_trace(go.Scatter(x=list(curve.keys()), y=list(curve.values()), mode="lines+markers", name="pass^k"))
    curve_fig.update_layout(title="pass^1..k curve", xaxis_title="k", yaxis_title="rate")
    st.plotly_chart(curve_fig, use_container_width=True)

    variance = report["variance_profile"]
    st.subheader("Variance profile")
    st.json(variance)

    accrual = report["error_accrual_curve"]
    if accrual:
        x = [point["turn_index"] for point in accrual]
        y = [point["p_still_on_policy"] for point in accrual]
        err_fig = go.Figure()
        err_fig.add_trace(go.Scatter(x=x, y=y, mode="lines+markers", name="on-policy survival"))
        err_fig.update_layout(
            title="Error-accrual curve: P(still on-policy | turn N)",
            xaxis_title="turn",
            yaxis_title="probability",
        )
        st.plotly_chart(err_fig, use_container_width=True)


def main() -> None:
    """CLI passthrough for direct dashboard execution."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="report/results.duckdb")
    args = parser.parse_args()
    render(args.db)


if __name__ == "__main__":
    main()
