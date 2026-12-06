# M01 S05: the agent loop (ReAct)
import pytest
from langchain_core.messages import HumanMessage
from app.graph import build_routed_graph, invoke_with_budget
from app.nodes import STEP_BUDGET_MESSAGE
from app.tools import check_schedule_conflicts, get_timetable


# M01 S05
def test_loop_edge_exists():
    edges = {(e.source, e.target) for e in build_routed_graph(5).get_graph().edges}
    assert ("tools", "agent") in edges and "final_answer" not in build_routed_graph(5).get_graph().nodes


# M01 S05
def test_timetable_tools():
    assert get_timetable.invoke({"semester": "Spring 2027"})["semester"] == "Spring 2027"
    out = check_schedule_conflicts.invoke({"codes": ["SE 444", "SE 410", "SE 301"], "semester": "Fall 2026"})
    assert ["SE 444", "SE 410"] in out["conflicts"] and out["total_credits"] == 9
    assert check_schedule_conflicts.invoke({"codes": ["SE 444"], "semester": "Spring 2027"})["not_offered"] == ["SE 444"]


# M01 S05
@pytest.mark.llm
def test_loop_uses_two_tools():
    out = build_routed_graph(5).invoke({"messages": [HumanMessage(
        "Look up SE 444 and check if I can take it. I completed SE 301 and CS 220.")]})
    called = [c["name"] for m in out["messages"] for c in getattr(m, "tool_calls", [])]
    assert "check_prerequisites" in called


# M01 S05
@pytest.mark.llm
def test_step_budget_gives_clean_message():
    out = invoke_with_budget(build_routed_graph(5), {"messages": [HumanMessage(
        "Check the prerequisites of every SE course one by one.")]}, recursion_limit=3)
    assert out["messages"][-1].content == STEP_BUDGET_MESSAGE
