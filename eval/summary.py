"""Summarise eval/traces.jsonl (M03 S12).

    python -m eval.summary [path]
"""
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

# M03 S12
DEFAULT = Path(__file__).resolve().parent / "traces.jsonl"


# M03 S12
def _pct(values, q):
    if not values:
        return None
    values = sorted(values)
    return values[min(len(values) - 1, int(round(q * (len(values) - 1))))]


# M03 S12: runs, error rate, p50/p95 latency, mean cost, top 3 tools, route distribution
def summarize(path=DEFAULT) -> dict:
    runs = [json.loads(l) for l in open(path) if l.strip()]
    lat = [r["latency_s"] for r in runs]
    node_time = Counter()
    for r in runs:
        for node, t in r.get("node_times", []):
            node_time[node] += t
    return {
        "runs": len(runs),
        "error_rate": round(sum(r["status"] == "error" for r in runs) / max(len(runs), 1), 3),
        "latency_p50": _pct(lat, 0.5),
        "latency_p95": _pct(lat, 0.95),
        "mean_cost_usd": round(statistics.mean(r["cost_usd"] for r in runs), 5) if runs else None,
        "top_tools": Counter(t["name"] for r in runs for t in r.get("tool_calls", [])).most_common(3),
        "routes": dict(Counter(r.get("route") for r in runs)),
        "complexity": dict(Counter(r.get("complexity") for r in runs)),
        "slowest_nodes_total_s": [(n, round(t, 2)) for n, t in node_time.most_common(5)],
        "security_events": dict(Counter(e.get("type") for r in runs for e in r.get("events", [])
                                        if e.get("event") == "security")),
    }


if __name__ == "__main__":
    for k, v in summarize(sys.argv[1] if len(sys.argv) > 1 else DEFAULT).items():
        print(f"{k:22} {v}")
