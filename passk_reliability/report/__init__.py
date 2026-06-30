"""Reporting interfaces for reliability result storage and dashboard rendering."""

from passk_reliability.report.store import fetch_latest_report, initialize_db, write_report

__all__ = ["initialize_db", "write_report", "fetch_latest_report"]
