# M02 S09: planning
import pytest
from langchain_core.messages import HumanMessage
from app.planning import planner, should_continue
from app.state import extend_or_reset


# M02 S09
def test_should_continue():
    assert should_continue({"plan": ["a"]}) == "executor"
    assert should_continue({"plan": []}) == "__end__"


# M02 S09
def test_past_steps_reducer_appends_and_resets():
    assert extend_or_reset([("a", "1")], [("b", "2")]) == [("a", "1"), ("b", "2")]
    assert extend_or_reset([("a", "1")], None) == []


# M02 S09
@pytest.mark.llm
def test_planner_writes_bounded_plan():
    out = planner({"messages": [HumanMessage("Plan my next two semesters with at most 15 credits each.")]})
    assert 1 <= len(out["plan"]) <= 6
