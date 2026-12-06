"""M01 S04 experiment: data questions with tools, and the two-round request that one round cannot do."""
from app.graph import build_routed_graph, build_single_node_graph
from eval.experiments.s01_baseline import QUESTIONS
from eval.experiments.common import ask, grade, save, table

# M01 S04
TWO_ROUND = "Look up SE 444 and tell me if I can take it. I completed SE 301 and CS 102."


# M01 S04
def main():
    data_qs = [q for q in QUESTIONS if q[2] != "general"]
    rows = []
    for name, g in [("S01", build_single_node_graph()), ("S04", build_routed_graph(4))]:
        for q, ref, kind in data_qs:
            r = ask(g, q)
            rows.append([name, q[:60], kind, grade(q, ref, r["answer"]).correct, [t["name"] for t in r["tool_calls"]]])
    r = ask(build_routed_graph(4), TWO_ROUND)
    trace = [(m.type, [c["name"] for c in getattr(m, "tool_calls", [])] or str(m.content)[:120])
             for m in r["values"]["messages"]]
    md = "### S04 tools vs no tools on the data questions (LLM-graded)\n\n" + table(
        ["version", "question", "needs", "correct", "tools called"], rows)
    md += "\n**Two-round request on S04:** " + TWO_ROUND + "\n\n" + table(["message", "tool calls / content"], trace)
    save("s04", {"rows": rows, "two_round": trace}, md)


if __name__ == "__main__":
    main()
