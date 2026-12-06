# M01 S03: conditional routing
import pytest
from langchain_core.messages import HumanMessage
from app.graph import build_routed_graph
from app.nodes import route_by_intent


# M01 S03
def test_route_by_intent_reads_state():
    assert route_by_intent({"intent": "gpa"}) == "gpa"


@pytest.mark.llm
@pytest.mark.parametrize("text,intent", [
    ("What is my GPA if I got A in 3 credits and B in 4?", "gpa"),
    ("Can I withdraw after week 10?", "policy"),
    ("What are the prerequisites of SE 444?", "course_info"),
])
# M01 S03
def test_router(text, intent):
    out = build_routed_graph(3).invoke({"messages": [HumanMessage(text)]})
    assert out["intent"] == intent
