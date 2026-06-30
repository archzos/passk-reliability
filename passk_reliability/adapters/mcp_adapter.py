"""MCP-target adapter using the generic script integration contract."""

from __future__ import annotations

from passk_reliability.adapters.generic_adapter import GenericAgentAdapter


class MCPAdapter(GenericAgentAdapter):
    """Alias adapter for MCP-style agents with script-backed integration."""
