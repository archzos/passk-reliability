"""LangGraph-target adapter using the generic script integration contract."""

from __future__ import annotations

from passk_reliability.adapters.generic_adapter import GenericAgentAdapter


class LangGraphAdapter(GenericAgentAdapter):
    """Alias adapter for LangGraph agents with script-backed integration."""
