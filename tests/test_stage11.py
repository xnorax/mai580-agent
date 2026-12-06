# M03 S11: human oversight
import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command
from app.graph import build_graph
from app.nodes import route_after_agent
from app.state import Context


# M03 S11
def test_write_tools_route_to_approval():
    call = lambda n: AIMessage("", tool_calls=[{"name": n, "args": {}, "id": "1"}])
    assert route_after_agent({"messages": [call("register_course")]}) == "approval"
    assert route_after_agent({"messages": [call("get_course")]}) == "tools"
    assert route_after_agent({"messages": [AIMessage("done")]}) == "__end__"


# M03 S11
@pytest.mark.llm
def test_write_action_pauses_and_resumes():
    graph = build_graph()
    cfg = {"configurable": {"thread_id": "hitl"}}
    ctx = Context(user_id="u1")
    out = graph.invoke({"messages": [HumanMessage("Register me in SE 301 for Fall 2026.")]}, cfg, context=ctx)
    assert "__interrupt__" in out
    graph.invoke(Command(resume={"action": "reject", "reason": "test"}), cfg, context=ctx)
    history = graph.get_state(cfg).values["messages"]
    assert any(m.type == "tool" and m.content.startswith("Rejected") for m in history)


# M03 S11
@pytest.mark.llm
def test_approved_write_executes():
    graph = build_graph()
    cfg = {"configurable": {"thread_id": "hitl2"}}
    ctx = Context(user_id="u1")
    graph.invoke({"messages": [HumanMessage("Register me in SE 301 for Fall 2026.")]}, cfg, context=ctx)
    graph.invoke(Command(resume={"action": "approve"}), cfg, context=ctx)
    history = graph.get_state(cfg).values["messages"]
    assert any(m.type == "tool" and m.content.startswith("MOCK: registered") for m in history)
