# M02 S10: hybrid architecture
import pytest
from langchain_core.messages import HumanMessage
from app.graph import build_graph
from app.nodes import classify_complexity, route_architecture


# M02 S10
def test_four_versions_compile():
    for version in ["direct", "workflow", "agent", "hybrid"]:
        assert build_graph(version, stage=10) is not None


# M02 S10
def test_route_architecture():
    assert route_architecture({"complexity": "complex"}) == "planner"
    assert route_architecture({"complexity": "predictable"}) == "workflow"
    assert route_architecture({"complexity": "simple", "intent": "other"}) == "direct_answer"
    assert route_architecture({"complexity": "simple", "intent": "course_info"}) == "agent"
    assert route_architecture({"complexity": "predictable", "needs_action": True}) == "agent"


@pytest.mark.llm
@pytest.mark.parametrize("text,level", [
    ("What is SE 444?", "simple"),
    ("Can I register for SE 444? I completed SE 301 and CS 220.", "predictable"),
    ("Plan my next two semesters with at most 15 credits each.", "complex"),
])
# M02 S10
def test_complexity_router(text, level):
    assert classify_complexity({"messages": [HumanMessage(text)]})["complexity"] == level
