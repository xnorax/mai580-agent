# M02 S06: short-term memory
import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from app.graph import build_routed_graph
from app.nodes import recent_messages


# M02 S06
def test_trim_never_orphans_tool_messages():
    msgs = []
    for i in range(20):
        msgs += [HumanMessage(f"q{i}"), AIMessage("", tool_calls=[{"name": "get_course", "args": {}, "id": f"c{i}"}]),
                 ToolMessage("r", tool_call_id=f"c{i}"), AIMessage(f"a{i}")]
    kept = recent_messages(msgs, max_messages=10)
    assert kept[0].type == "human" and len(kept) <= 10


# M02 S06
@pytest.mark.llm
def test_memory_within_thread():
    graph = build_routed_graph(6)
    cfg = {"configurable": {"thread_id": "t-test"}}
    graph.invoke({"messages": [HumanMessage("My name is Sara.")]}, cfg)
    out = graph.invoke({"messages": [HumanMessage("What is my name?")]}, cfg)
    assert "Sara" in out["messages"][-1].content


# M02 S06
@pytest.mark.llm
def test_new_thread_forgets():
    graph = build_routed_graph(6)
    graph.invoke({"messages": [HumanMessage("My name is Sara.")]}, {"configurable": {"thread_id": "a"}})
    out = graph.invoke({"messages": [HumanMessage("What is my name?")]}, {"configurable": {"thread_id": "b"}})
    assert "Sara" not in out["messages"][-1].content
