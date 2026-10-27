"""Unit tests for LeetForge graph state and serialization (Test Group R)."""

import json

from app.graph.state import LeetForgeState, create_initial_state, serialize_graph_state
from app.leetcode.schemas import ProblemExample, LeetCodeProblem


def test_create_initial_state_defaults() -> None:
    """Verify that create_initial_state produces clean, typed defaults."""
    state = create_initial_state(problem_id=1)

    assert state["problem_id"] == 1
    assert state["problem"] is None
    assert state["solutions"] is None
    assert state["test_generation"] is None
    assert state["evaluation"] is None
    assert state["status"] == "pending"
    assert state["current_stage"] == "init"
    assert state["error"] is None
    assert state["warnings"] == []


def test_serialize_graph_state_empty() -> None:
    """Verify that empty initial state serializes to JSON cleanly."""
    state = create_initial_state(problem_id=42)
    serialized = serialize_graph_state(state)

    # Must be valid JSON string
    json_str = json.dumps(serialized)
    assert json_str is not None

    assert serialized["problem_id"] == 42
    assert serialized["status"] == "pending"
    assert serialized["problem"] is None
    assert serialized["solutions"] is None
    assert serialized["test_generation"] is None
    assert serialized["evaluation"] is None


def test_serialize_graph_state_with_problem() -> None:
    """Verify serialization converts Pydantic objects into dicts."""
    state = create_initial_state(problem_id=1)
    state["problem"] = LeetCodeProblem(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        difficulty="Easy",
        description_text="Find indices.",
        description_html="<p>Find indices.</p>",
        examples=[ProblemExample(example_number=1, input="[2,7], 9", output="[0,1]")],
        constraints=["2 <= nums.length <= 10^4"],
        cpp_starter_code="class Solution {};",
    )
    state["warnings"] = ["Test warning"]

    serialized = serialize_graph_state(state)
    json_str = json.dumps(serialized)
    assert "Two Sum" in json_str
    assert serialized["problem"]["problem_id"] == 1
    assert serialized["warnings"] == ["Test warning"]


def test_state_does_not_contain_credentials() -> None:
    """Verify graph state definition does not contain or leak API keys."""
    state = create_initial_state(1)
    serialized = serialize_graph_state(state)
    assert "api_key" not in serialized
    assert "gemini_api_key" not in serialized
    assert "google_api_key" not in serialized
