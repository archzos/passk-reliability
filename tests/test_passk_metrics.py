from passk_reliability.metrics import (
    compute_variance_profile,
    pass_at_1_rate,
    pass_caret_rate,
    task_pass_caret,
    validate_pass_caret_sanity,
)
from passk_reliability.models import TaskDefinition, TaskRun, TrialResult


def _task_run(task_id: str, outcomes: list[bool]) -> TaskRun:
    task = TaskDefinition(task_id=task_id, domain="test", prompt="p")
    trials = [
        TrialResult(task_id=task_id, trial_index=i + 1, success=outcome, response_text="x")
        for i, outcome in enumerate(outcomes)
    ]
    return TaskRun(task=task, trials=trials)


def test_pass_caret_is_one_only_when_all_trials_pass() -> None:
    run = _task_run("t1", [True] * 8)
    assert task_pass_caret(run, 8) == 1


def test_pass_caret_is_zero_on_any_single_failure() -> None:
    run = _task_run("t2", [True, True, True, False, True, True, True, True])
    assert task_pass_caret(run, 8) == 0


def test_variance_profile_on_known_distribution() -> None:
    runs = [
        _task_run("a", [True] * 8),
        _task_run("b", [False] * 8),
        _task_run("c", [True, False, True, False, True, False, True, False]),
    ]
    profile = compute_variance_profile(runs, 8)
    assert abs(profile.mean_success_rate - 0.5) < 1e-9
    assert profile.stddev_success_rate > 0.0
    assert abs(profile.flakiness_index - (1 / 3)) < 1e-9


def test_pass_caret_rate_is_never_above_pass_at_1_rate() -> None:
    runs = [
        _task_run("x", [True, False, True, True, True, True, True, True]),
        _task_run("y", [True, True, True, True, True, True, True, True]),
        _task_run("z", [False, False, False, False, False, False, False, False]),
    ]
    assert pass_caret_rate(runs, 8) <= pass_at_1_rate(runs)
    validate_pass_caret_sanity(runs, 8)
