from passk_reliability.metrics import compute_error_accrual_curve
from passk_reliability.models import TaskDefinition, TaskRun, TrialResult


def test_error_accrual_curve_decreases_when_policy_breaks_later() -> None:
    task = TaskDefinition(task_id="t1", domain="demo", prompt="p")
    trials = [
        TrialResult(task_id="t1", trial_index=1, success=True, response_text="x", on_policy_by_turn=[True, True, True]),
        TrialResult(task_id="t1", trial_index=2, success=False, response_text="x", on_policy_by_turn=[True, False, False]),
        TrialResult(task_id="t1", trial_index=3, success=False, response_text="x", on_policy_by_turn=[True, True, False]),
    ]
    curve = compute_error_accrual_curve([TaskRun(task=task, trials=trials)], 3)
    probs = [point.p_still_on_policy for point in curve]
    assert probs[0] >= probs[1] >= probs[2]
