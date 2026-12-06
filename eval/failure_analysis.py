"""Failure analysis (M03 S13): categorise every failed case of a results file.

    python -m eval.failure_analysis results_s13.json
"""
import json
import sys
from collections import Counter
from pathlib import Path

# M03 S13
EVAL = Path(__file__).resolve().parent
# M03 S13
CASES = {json.loads(l)["id"]: json.loads(l) for l in open(EVAL / "testset.jsonl") if l.strip()}


# M03 S13: misroute, wrong tool, bad arguments, retrieval miss, hallucination, gave up (+ blocked from S14)
def categorise(row: dict) -> str:
    case = CASES[row["id"]]
    answer = row.get("answer") or ""
    if row.get("blocked"):
        return "blocked by guard"
    if row["status"] == "error" or row.get("abstained") or "step budget" in answer or "could not" in answer.lower():
        return "gave up"
    if row.get("route_ok") is False:
        return "misroute"
    if not row["tools_ok"]:
        return "wrong tool"
    if any(e.get("event") == "retrieval" for e in row.get("events", [])) and case.get("source") and not any(
            case["source"] in e.get("sources", []) for e in row.get("events", []) if e.get("event") == "retrieval"):
        return "retrieval miss"
    if "error" in json.dumps(row.get("called", [])).lower():
        return "bad arguments"
    return "hallucination"


# M03 S13
def analyse(path) -> dict:
    data = json.load(open(EVAL / path if not Path(path).exists() else path))
    failed = [r for r in data["rows"] if not r["correct"]]
    counts = Counter(categorise(r) for r in failed)
    return {"version": data["version"], "n_rows": len(data["rows"]), "n_failed": len(failed),
            "counts": dict(counts.most_common()),
            "failed": [{"id": r["id"], "repeat": r["repeat"], "category": categorise(r), "reason": r["judge_reason"]}
                       for r in failed]}


if __name__ == "__main__":
    a = analyse(sys.argv[1])
    print(json.dumps({k: a[k] for k in ("version", "n_rows", "n_failed", "counts")}, indent=2))
    for f in a["failed"]:
        print(f"  {f['id']} (rep {f['repeat']}) {f['category']}: {f['reason'][:120]}")
