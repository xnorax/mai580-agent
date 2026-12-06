# M02 S07: long-term memory
import pytest
from langchain_core.messages import HumanMessage
from langgraph.store.memory import InMemoryStore
from app.graph import build_graph, build_routed_graph
from app.nodes import forget_profile
from app.state import Context


# M02 S07
def test_forget_deletes_profile():
    store = InMemoryStore()
    store.put(("students", "u9"), "profile", {"completed": ["SE 301"]})
    forget_profile(store, "u9")
    assert store.get(("students", "u9"), "profile") is None


# M02 S07
@pytest.mark.llm
@pytest.mark.parametrize("builder", [lambda: build_routed_graph(7), build_graph])
def test_profile_survives_new_thread(builder):
    graph = builder()
    ctx = Context(user_id="u1")
    graph.invoke({"messages": [HumanMessage("I completed SE 301 and CS 220.")]},
                 {"configurable": {"thread_id": "x1"}}, context=ctx)
    out = graph.invoke({"messages": [HumanMessage("Which courses have I completed?")]},
                       {"configurable": {"thread_id": "x2"}}, context=ctx)
    assert "SE 301" in out["messages"][-1].content


# M02 S07
@pytest.mark.llm
def test_users_are_separated():
    graph = build_routed_graph(7)
    graph.invoke({"messages": [HumanMessage("I completed SE 301.")]},
                 {"configurable": {"thread_id": "a1"}}, context=Context(user_id="A"))
    assert graph.store.get(("students", "B"), "profile") is None
    assert "SE 301" in graph.store.get(("students", "A"), "profile").value["completed"]
