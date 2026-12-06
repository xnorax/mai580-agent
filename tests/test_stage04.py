# M01 S04: tool use (tools are tested without the LLM)
from app.graph import build_routed_graph
from app.tools import calculate_gpa, check_prerequisites, get_course, CATALOGUE


# M01 S04
def test_gpa_tool():
    assert calculate_gpa.invoke({"courses": [{"credits": 3, "grade": "A"},
                                             {"credits": 3, "grade": "C"}]}) == 3.0


# M01 S04
def test_gpa_tool_rejects_bad_grade():
    assert str(calculate_gpa.invoke({"courses": [{"credits": 3, "grade": "Z"}]})).startswith("error")


# M01 S04
def test_prereq_tool():
    out = check_prerequisites.invoke({"code": "SE 444", "completed": ["SE 301"]})
    assert out == {"eligible": False, "missing": ["CS 220"]}


# M01 S04
def test_get_course_normalises_code():
    assert get_course.invoke({"code": "se444"})["title"] == "Software Security"
    assert "error" in get_course.invoke({"code": "XX 999"})


# M01 S04
def test_catalogue_has_15_entries():
    assert len(CATALOGUE) >= 15


# M01 S04
def test_one_tool_round_shape():
    edges = {(e.source, e.target) for e in build_routed_graph(4).get_graph().edges}
    assert ("tools", "final_answer") in edges and ("tools", "agent") not in edges
