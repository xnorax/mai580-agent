"""M01 S05 experiment: one tool round (S04) vs the ReAct loop (S05) on 10 multi-step requests."""
from langchain.agents import create_agent
from app.graph import build_routed_graph
from app.llm import model
from app.tools import TOOLS_S05
from eval.experiments.common import ask, grade, load, mean, pmap, save, table


# M01 S05
def main():
    cases = load("multistep.jsonl")
    out, rows = {}, []
    for name, g in [("S04 one round", build_routed_graph(4)), ("S05 loop", build_routed_graph(5))]:
        # M01 S05
        def one(c):
            r = ask(g, c["input"], recursion_limit=12)
            return {"id": c["id"], "success": grade(c["input"], c["reference"], r["answer"]).correct,
                    "tool_calls": len(r["tool_calls"]), "tools": [t["name"] for t in r["tool_calls"]],
                    "tokens": r["tokens_in"] + r["tokens_out"], "status": r["status"], "answer": r["answer"]}
        out[name] = pmap(one, cases)
        rows.append([name, mean([x["success"] for x in out[name]]), mean([x["tool_calls"] for x in out[name]]),
                     mean([x["tokens"] for x in out[name]])])
    per = [[c["id"], out["S04 one round"][i]["success"], out["S05 loop"][i]["success"], out["S05 loop"][i]["tools"]]
           for i, c in enumerate(cases)]
    md = "### S05 one tool round vs agent loop (10 multi-step requests, LLM-graded)\n\n" + table(
        ["version", "task success", "tool calls", "tokens"], rows)
    md += "\n" + table(["case", "S04 ok", "S05 ok", "S05 tools (look for repeats = unnecessary calls)"], per)
    # M01 S05: the prebuilt create_agent builds the same loop
    prebuilt = create_agent(model, tools=TOOLS_S05)
    md += "\n**create_agent diagram** (compare with our hand-built loop):\n\n```mermaid\n" + prebuilt.get_graph().draw_mermaid() + "```\n"
    save("s05", out, md)


if __name__ == "__main__":
    main()
