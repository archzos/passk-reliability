"""Common adapter interface for running one task trial on any agent framework."""

from __future__ import annotations

from abc import ABC, abstractmethod

from passk_reliability.models import TaskDefinition, TrialResult


class AgentAdapter(ABC):
    """Abstract adapter contract used by runner orchestration."""

    @abstractmethod
    def run_task(self, task: TaskDefinition, trial_index: int) -> TrialResult:
        """Execute one task trial and return a normalized TrialResult."""
