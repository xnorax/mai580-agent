# M04 S15: reflection and recovery
from app.reflection import collect_evidence, route_after_validate


def test_retry_is_bounded():
    assert route_after_validate({"evaluation_score": 0.0, "retry_count": 0}) == "add_critique"
    assert route_after_validate({"evaluation_score": 0.0, "retry_count": 2}) == "abstain"
    assert route_after_validate({"evaluation_score": 1.0, "retry_count": 0}) == "respond"


# M04 S15
def test_evidence_includes_all_sources():
    ev = collect_evidence({"messages": [], "retrieved_docs": [{"text": "doc"}],
                           "workflow_facts": [{"tool": "x"}], "past_steps": [("s", "r")]})
    assert "doc" in ev and any("STEP s" in e for e in ev)
