"""Task suite loader for domain-agnostic reliability task definitions."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from passk_reliability.models import TaskDefinition


def load_task_suite(path: str) -> list[TaskDefinition]:
    """Load tasks from YAML or JSON into TaskDefinition records."""
    suite_path = Path(path)
    if not suite_path.exists():
        raise FileNotFoundError(f"Task suite not found: {path}")

    raw: dict
    if suite_path.suffix.lower() in {".yaml", ".yml"}:
        raw = yaml.safe_load(suite_path.read_text(encoding="utf-8"))
    elif suite_path.suffix.lower() == ".json":
        raw = json.loads(suite_path.read_text(encoding="utf-8"))
    else:
        raise ValueError("Task suite must be .yaml/.yml or .json")

    items = raw.get("tasks", [])
    tasks: list[TaskDefinition] = []
    for item in items:
        tasks.append(
            TaskDefinition(
                task_id=str(item["id"]),
                domain=str(item.get("domain", "generic")),
                prompt=str(item["prompt"]),
                success_criteria=dict(item.get("success_criteria", {})),
                policy_constraints=dict(item.get("policy_constraints", {})),
            )
        )
    return tasks
