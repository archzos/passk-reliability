from passk_reliability.metrics import compute_variance_profile
from passk_reliability.models import TaskDefinition, TaskRun, TrialResult


def _make(task_id: str, outcomes: list[bool]) -> TaskRun:
    task = TaskDefinition(task_id=task_id, domain="demo", prompt="p")
    trials = [TrialResult(task_id=task_id, trial_index=i + 1, success=o, response_text="r") for i, o in enumerate(outcomes)]
    return TaskRun(task=task, trials=trials)


def test_flakiness_index_counts_partial_success_tasks_only() -> None:
    runs = [
        _make("t1", [True] * 8),
        _make("t2", [False] * 8),
        _make("t3", [True, False, True, False, True, False, True, False]),
        _make("t4", [True, True, False, True, True, False, True, True]),
    ]
    profile = compute_variance_profile(runs, 8)
    assert abs(profile.flakiness_index - 0.5) < 1e-9
