"""M01 S02 experiment: single node vs analyze->generate->review on the same 10 questions."""
from app.graph import build_sequential_graph, build_single_node_graph
from eval.experiments.common import ask, grade, load, mean, pmap, save, table

IDS = ["c01", "c02", "c03", "c09", "c10", "c15", "c20", "c23", "c30", "c41"]


# M01 S02
def main():
    cases = [c for c in load("testset.jsonl") if c["id"] in IDS]
    out, rows = {}, []
    for name, build in [("S01 single node", build_single_node_graph), ("S02 workflow", build_sequential_graph)]:
        g = build()
        # M01 S02
        def one(c):
            r = ask(g, c["input"])
            gr = grade(c["input"], c["reference"], r["answer"])
            return {"id": c["id"], "quality": gr.quality, "correct": gr.correct, "latency": r["latency_s"],
                    "tokens": r["tokens_in"] + r["tokens_out"], "llm_calls": r["llm_calls"], "answer": r["answer"]}
        res = pmap(one, cases)
        out[name] = res
        rows.append([name, mean([x["quality"] for x in res]), mean([x["correct"] for x in res]),
                     mean([x["latency"] for x in res]), mean([x["tokens"] for x in res]), mean([x["llm_calls"] for x in res])])
    per_q = [[c["id"], out["S01 single node"][i]["quality"], out["S02 workflow"][i]["quality"]] for i, c in enumerate(cases)]
    md = "### S02 single node vs sequential workflow (10 questions; quality 1–5 LLM-rated)\n\n" + table(
        ["version", "quality (1–5)", "correct", "latency s", "tokens", "LLM calls"], rows)
    md += "\nPer question quality:\n\n" + table(["case", "S01", "S02"], per_q)
    save("s02", out, md)


if __name__ == "__main__":
    main()
