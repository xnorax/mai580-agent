# M01 S02: a sequential workflow
import pytest
from langchain_core.messages import HumanMessage
from app.graph import build_sequential_graph


# M01 S02
def test_workflow_shape():
    edges = {(e.source, e.target) for e in build_sequential_graph().get_graph().edges}
    assert {("analyze", "generate"), ("generate", "review")} <= edges


# M01 S02
@pytest.mark.llm
def test_workflow_visits_three_nodes():
    graph = build_sequential_graph()
    visited = [list(u)[0] for u in graph.stream(
        {"messages": [HumanMessage("What is a credit hour?")]}, stream_mode="updates")]
    assert visited == ["analyze", "generate", "review"]
