"""M03 S12 experiment: run the 30 Stage 10 requests through the hybrid with tracing; analyse from traces only."""
import json
from collections import defaultdict
from langchain_core.messages import HumanMessage
from app.monitor import run_traced
from app.state import Context
from eval.experiments.common import ROOT, grade, load, mean, pmap, save, table
from eval.summary import summarize
from eval.versions import VERSIONS

# M03 S12
LOG = ROOT / "eval" / "traces.jsonl"


# M03 S12
def main():
    g = VERSIONS["s13"][1]()                 # hybrid + approvals (the system at Stage 12/13)
    cases = load("architectures.jsonl")
    # M03 S12
    def one(c):
        r = run_traced(g, {"messages": [HumanMessage(c["input"])]}, {"configurable": {"thread_id": f"s12-{c['id']}"}},
                       Context(user_id=f"s12-{c['id']}"), log=LOG, on_interrupt=lambda p: {"action": "approve"},
                       extra={"experiment": "s12", "case": c["id"]})
        return {**r, "correct": grade(c["input"], c["reference"], r["answer"] or "").correct}
    runs = pmap(one, cases, workers=6)
    s = summarize(LOG)
    per_node = defaultdict(list)
    for r in runs:
        for n, t in r["node_times"]:
            per_node[n].append(t)
    slow = sorted(((n, mean(ts), len(ts)) for n, ts in per_node.items()), key=lambda x: -x[1])[:5]
    dear = max(runs, key=lambda r: r["cost_usd"])
    failed = [r for r in runs if not r["correct"]]
    md = "### S12 monitoring (30 requests, hybrid, from eval/traces.jsonl)\n\n" + table(["metric", "value"], [[k, v] for k, v in s.items()])
    md += "\n**Slowest nodes (mean seconds per call):**\n\n" + table(["node", "mean s", "calls"], slow)
    md += f"\n**Most expensive request:** `{dear['case']}` ${dear['cost_usd']} ({dear['tokens_in']}+{dear['tokens_out']} tokens, " \
          f"{dear['llm_calls']} LLM calls, route {dear['route']}/{dear['complexity']}): {dear['input'][:120]}\n"
    if failed:
        f = failed[0]
        md += f"\n**One failure explained from its trace** — `{f['case']}` run `{f['run_id']}`\n\n- input: {f['input']}\n" \
              f"- route: {f['route']} / {f['complexity']}\n- nodes: {' → '.join(f['nodes'])}\n" \
              f"- tool calls: {json.dumps(f['tool_calls'])}\n- events: {json.dumps(f['events'])[:400]}\n- answer: {(f['answer'] or '')[:300]}\n"
    save("s12", {"summary": s, "slow": slow, "failed": [r["case"] for r in failed]}, md)


if __name__ == "__main__":
    main()
