"""M02 S09 experiment: Stage 5 agent vs planner on 8 long requests; one full plan trace saved to notes/."""
from langchain_core.messages import HumanMessage
from app.graph import build_planner_graph, build_react_graph
from app.state import Context
from app.tools import TOOLS_S08
from eval.experiments.common import ROOT, ask, grade, load, mean, pmap, save, table


# M02 S09
def main():
    cases = load("long_requests.jsonl")
    out, rows = {}, []
    for name, g in [("S05 agent loop", build_react_graph(TOOLS_S08)), ("S09 planner", build_planner_graph(TOOLS_S08))]:
        # M02 S09
        def one(c):
            r = ask(g, c["input"], recursion_limit=60)
            return {"id": c["id"], "complete": grade(c["input"], c["reference"], r["answer"]).correct,
                    "tool_calls": len(r["tool_calls"]), "tokens": r["tokens_in"] + r["tokens_out"],
                    "latency": r["latency_s"], "status": r["status"], "answer": r["answer"]}
        out[name] = res = pmap(one, cases, workers=4)
        rows.append([name, mean([x["complete"] for x in res]), mean([x["tool_calls"] for x in res]),
                     mean([x["tokens"] for x in res]), mean([x["latency"] for x in res])])
    per = [[c["id"], out["S05 agent loop"][i]["complete"], out["S09 planner"][i]["complete"]] for i, c in enumerate(cases)]
    md = "### S09 agent loop vs plan-and-execute (8 long requests, completion LLM-graded)\n\n" + table(
        ["version", "plan completion", "tool calls", "tokens", "latency s"], rows) + "\n" + table(["case", "agent", "planner"], per)
    # M02 S09: one full plan trace (stream_mode="updates") for the notes
    trace = ["# S09 plan trace\n", f"Request: {cases[0]['input']}\n"]
    for u in build_planner_graph(TOOLS_S08).stream({"messages": [HumanMessage(cases[0]["input"])]},
                                                   {"recursion_limit": 60}, context=Context(user_id="trace"),
                                                   stream_mode="updates"):
        for node, upd in u.items():
            if node == "planner":
                trace.append(f"\n## planner\n" + "\n".join(f"{i+1}. {s}" for i, s in enumerate(upd["plan"])))
            elif node == "executor":
                step, result = upd["past_steps"][0]
                trace.append(f"\n## executor — {step}\n\n{result}")
            elif node == "replanner":
                trace.append("\n## replanner\n" + (f"remaining: {upd['plan']}" if upd.get("plan") else
                                                   f"done. Final answer:\n\n{upd['messages'][0].content}"))
    (ROOT / "notes" / "plan_trace_s09.md").write_text("\n".join(trace) + "\n")
    save("s09", out, md)


if __name__ == "__main__":
    main()
