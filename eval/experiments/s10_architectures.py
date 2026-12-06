"""M02 S10 experiment (headline): four versions on the same 30 requests (10 per complexity class)."""
from app.monitor import PRICE_PER_1M
from eval.experiments.common import ask, grade, load, mean, pmap, save, table
from eval.versions import VERSIONS

# M02 S10
NAMES = ["s10_direct", "s10_workflow", "s10_agent", "s10_hybrid"]


# M02 S10
def main():
    cases = load("architectures.jsonl")
    out = {}
    for v in NAMES:
        g = VERSIONS[v][1]()
        # M02 S10
        def one(c):
            r = ask(g, c["input"], recursion_limit=60)
            return {"id": c["id"], "class": c["class"], "success": grade(c["input"], c["reference"], r["answer"]).correct,
                    "complexity": r["complexity"], "tokens": r["tokens_in"] + r["tokens_out"],
                    "latency": r["latency_s"], "cost": r["cost_usd"], "status": r["status"], "answer": r["answer"]}
        out[v] = pmap(one, cases, workers=6)
    report(out)


# M02 S10: tables and charts from the saved rows (python -m eval.experiments.s10_architectures --report)
def report(out):
    rows = []
    for v in NAMES:
        res = out[v]
        for cls in ["simple", "predictable", "complex", "all"]:
            sub = [x for x in res if cls in ("all", x["class"])]
            rows.append([v, cls, mean([x["success"] for x in sub]), mean([x["tokens"] for x in sub]),
                         mean([x["latency"] for x in sub]), round(sum(x["cost"] for x in sub) / len(sub), 5)])
    hyb = out["s10_hybrid"]
    misroutes = [[x["id"], x["class"], x["complexity"], x["success"]] for x in hyb
                 if x["complexity"] != x["class"]]
    md = (f"### S10 four architectures (30 requests; success LLM-graded; cost at ${PRICE_PER_1M['input']:.2f} in / "
          f"${PRICE_PER_1M['output']:.2f} out per 1M tokens)\n\n")
    md += table(["version", "class", "task success", "tokens", "latency s", "cost $"], rows)
    md += "\n**Hybrid misroutes** (router label ≠ request class):\n\n" + (table(["case", "class", "routed as", "success"], misroutes) if misroutes else "none\n")
    alls = [r for r in rows if r[1] == "all"]
    md += "\n```mermaid\nxychart-beta\n  title \"Task success (%) per version\"\n  x-axis [direct, workflow, agent, hybrid]\n  y-axis 0 --> 100\n"
    md += "  bar [" + ", ".join(str(round(100 * (r[2] or 0))) for r in alls) + "]\n```\n"
    md += "\n```mermaid\nxychart-beta\n  title \"Mean cost per request (micro-dollars)\"\n  x-axis [direct, workflow, agent, hybrid]\n"
    md += "  bar [" + ", ".join(str(round(1e6 * (r[5] or 0))) for r in alls) + "]\n```\n"
    save("s10", out, md)


if __name__ == "__main__":
    import json, sys
    from eval.experiments.common import RESULTS
    report(json.load(open(RESULTS / "s10.json"))) if "--report" in sys.argv else main()
