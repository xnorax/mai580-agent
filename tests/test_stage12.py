# M03 S12: monitoring
import json
import pytest
from langchain_core.messages import HumanMessage
from app.graph import build_graph
from app.monitor import cost_usd, run_traced
from app.state import Context
from eval.summary import summarize


# M03 S12
def test_cost():
    assert cost_usd(1_000_000, 0) == 0.40


# M03 S12
def test_summary_from_traces(tmp_path):
    log = tmp_path / "t.jsonl"
    rows = [{"status": "ok", "latency_s": i, "cost_usd": 0.001, "route": "gpa",
             "tool_calls": [{"name": "calculate_gpa"}], "nodes": ["a"]} for i in range(1, 11)]
    rows[0]["status"] = "error"
    log.write_text("\n".join(json.dumps(r) for r in rows))
    s = summarize(log)
    assert s["runs"] == 10 and s["error_rate"] == 0.1 and s["top_tools"][0][0] == "calculate_gpa"


# M03 S12
@pytest.mark.llm
def test_trace_written(tmp_path):
    graph = build_graph()
    run = run_traced(graph, {"messages": [HumanMessage("What is SE 444?")]},
                     {"configurable": {"thread_id": "m1"}}, Context(user_id="u1"),
                     log=tmp_path / "t.jsonl")
    assert run["status"] == "ok" and run["nodes"] and run["latency_s"] > 0
    assert run["tokens_in"] > 0 and (tmp_path / "t.jsonl").exists()
