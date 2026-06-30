"""Bring-your-own-agent adapter loading a local Python script entrypoint."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any

from passk_reliability.adapters.base import AgentAdapter
from passk_reliability.models import TaskDefinition, TrialResult


class GenericAgentAdapter(AgentAdapter):
    """Loads script with `run_task(task: dict, trial_index: int) -> dict`."""

    def __init__(self, script_path: str) -> None:
        self.script_path = script_path
        self._module = self._load_module(script_path)
        if not hasattr(self._module, "run_task"):
            raise ValueError("Agent script must expose run_task(task, trial_index)")

    def _load_module(self, script_path: str):
        path = Path(script_path)
        if not path.exists():
            raise FileNotFoundError(f"Agent script not found: {script_path}")
        spec = importlib.util.spec_from_file_location("agent_module", str(path))
        if spec is None or spec.loader is None:
            raise RuntimeError(f"Could not load script: {script_path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def run_task(self, task: TaskDefinition, trial_index: int) -> TrialResult:
        payload = {
            "id": task.task_id,
            "domain": task.domain,
            "prompt": task.prompt,
            "success_criteria": task.success_criteria,
            "policy_constraints": task.policy_constraints,
        }
        out: dict[str, Any] = self._module.run_task(payload, trial_index)
        return TrialResult(
            task_id=task.task_id,
            trial_index=trial_index,
            success=bool(out.get("success", False)),
            response_text=str(out.get("response_text", "")),
            tool_calls=list(out.get("tool_calls", [])),
            on_policy_by_turn=list(out.get("on_policy_by_turn", [])),
            policy_violations=list(out.get("policy_violations", [])),
            metadata=dict(out.get("metadata", {})),
        )
