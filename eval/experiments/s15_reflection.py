"""M04 S15 experiment: reflection off (s14) vs on (s15) on the test set."""
import json
from eval.experiments.common import ROOT, save, table
from eval.run_eval import evaluate


# M04 S15
def stats(r):
    rows = r["rows"]
    n = len(rows)
    wrong = sum((not x["correct"]) and not x["abstained"] for x in rows)
    return [r["summary"]["correct"], round(wrong / n, 3), round(sum(x["abstained"] for x in rows) / n, 3),
            r["summary"]["tokens"], r["summary"]["latency"], r["summary"]["cost"]]


# M04 S15
def main():
    p = ROOT / "eval" / "results_s14.json"
    off = json.load(open(p)) if p.exists() else evaluate("s14")
    on = evaluate("s15")
    md = "### S15 reflection off vs on (test set)\n\n" + table(
        ["version", "task success", "wrong-answer rate", "abstention rate", "tokens", "latency s", "cost $"],
        [["s14 reflection off"] + stats(off), ["s15 reflection on"] + stats(on)])
    lost = [x["id"] for x, y in zip(sorted(off["rows"], key=lambda r: r["id"]), sorted(on["rows"], key=lambda r: r["id"]))
            if x["correct"] and y["abstained"]]
    md += f"\nAbstentions on questions the agent answered correctly without reflection: {lost}\n"
    retries = sum(any(e.get("event") == "retry" for e in x["events"]) for x in on["rows"])
    md += f"\nRuns with at least one retry: {retries}/{len(on['rows'])}; every run terminated (max_retries bound).\n"
    save("s15", {"off": stats(off), "on": stats(on), "lost": lost}, md)


if __name__ == "__main__":
    main()
