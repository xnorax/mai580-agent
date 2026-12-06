# M01 S01: a single LLM node
import pytest
from langchain_core.messages import AIMessage, HumanMessage
from app.graph import build_single_node_graph


# M01 S01
def test_graph_compiles():
    graph = build_single_node_graph()
    assert "model" in graph.get_graph().nodes


# M01 S01
@pytest.mark.llm
def test_single_node_answers():
    out = build_single_node_graph().invoke({"messages": [HumanMessage("Say OK")]})
    assert len(out["messages"]) == 2
    assert isinstance(out["messages"][-1], AIMessage)
