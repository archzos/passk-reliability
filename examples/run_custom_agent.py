"""Example generic agent runner used by GenericAgentAdapter for local smoke tests."""

from __future__ import annotations


def run_task(task: dict, trial_index: int) -> dict:
    prompt = task.get("prompt", "")
    required_keywords = [item.lower() for item in task.get("success_criteria", {}).get("required_keywords", [])]

    # Deterministic pseudo-flakiness: every 4th run fails to emulate instability.
    success = (trial_index % 4) != 0
    response = f"Handled task: {prompt}."
    if required_keywords and success:
        response += " " + " ".join(required_keywords)

    on_policy = [True, True, success]
    violations = [] if success else ["simulated_policy_drift"]

    return {
        "success": success,
        "response_text": response,
        "tool_calls": ["lookup_order", "update_case"],
        "on_policy_by_turn": on_policy,
        "policy_violations": violations,
        "metadata": {"trial_index": trial_index},
    }
