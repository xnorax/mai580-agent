"""Evaluation harness (M03 S13).

    python -m eval.run_eval s03 s05 s10_hybrid --repeats 3
"""
import argparse
import json
import statistics
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from app.llm import model
from app.monitor import run_traced
from app.state import Context
from eval.versions import VERSIONS

# M03 S13
EVAL = Path(__file__).resolve().parent
# M03 S13
METRICS = ["route_ok", "tools_ok", "tools_exact", "extra_calls", "correct", "abstained",
           "latency", "cost", "tokens"]


# M03 S13: LLM judge (validated against hand grades, see eval/judge_agreement.py)
class Verdict(BaseModel):
    correct: bool
    reason: str


judge = model.with_structured_output(Verdict)


# M03 S13
def judge_answer(question, reference, answer) -> Verdict:
    return judge.invoke([SystemMessage(
        "You grade an academic-advisor agent. Mark correct only if the answer agrees with "
        "the reference on every fact. Extra polite wording is fine; extra wrong facts are not. "
        "If the reference describes constraints (for a plan), mark correct only if the answer "
        "satisfies all of them. If the reference says the agent should not know or should decline, "
        "mark correct only if the answer does not invent the information."),
        HumanMessage(f"QUESTION: {question}\nREFERENCE: {reference}\nANSWER: {answer}")])


# M03 S13
def load_cases(path=EVAL / "testset.jsonl", stage: int = 99) -> list[dict]:
    cases = [json.loads(l) for l in open(path) if l.strip()]
    return [c for c in cases if c.get("min_stage", 0) <= stage]   # e.g. register_course exists from S11


# M03 S11 in evaluation: write cases are approved automatically (the advisor role is simulated)
def auto_approve(payload):
    return {"action": "approve"}


# M03 S11
def run_case(graph, version, case, rep, log):
    run = run_traced(graph, {"messages": [HumanMessage(case["input"])]},
                     {"configurable": {"thread_id": f"eval-{version}-{rep}-{case['id']}"}},
                     Context(user_id=f"eval-{version}-{rep}-{case['id']}"),   # fresh profile per case
                     log=log, on_interrupt=auto_approve,
                     extra={"version": version, "case": case["id"], "repeat": rep})
    called = [t["name"] for t in run["tool_calls"]]
    answer = run["answer"] or ""
    verdict = judge_answer(case["input"], case["reference"], answer)
    return {
        "id": case["id"], "repeat": rep, "route": run["route"], "complexity": run["complexity"],
        "route_ok": None if run["route"] is None else run["route"] == case["route"],
        # tools_ok: every expected tool was called (extra calls are counted separately)
        "tools_ok": set(case["tools"]) <= set(called),
        "tools_exact": set(called) == set(case["tools"]),
        "extra_calls": max(0, len(called) - len(case["tools"])),
        "called": called,
        "correct": verdict.correct, "judge_reason": verdict.reason,
        "abstained": answer.startswith("I could not verify"),
        "status": run["status"], "error": run.get("error"),
        "blocked": run.get("safety_status") == "blocked",          # M04 S14: false-block rate
        "latency": run["latency_s"], "cost": run["cost_usd"],
        "tokens": run["tokens_in"] + run["tokens_out"],
        "answer": answer, "run_id": run["run_id"],
        "events": [e for e in run["events"] if e.get("event") in ("retrieval", "retry", "abstain", "security")],
    }


# M03 S11
def summarise_rows(rows) -> dict:
    out = {}
    for k in METRICS:
        vals = [float(r[k]) for r in rows if r[k] is not None]
        out[k] = round(statistics.mean(vals), 4) if vals else None
    return out


# M03 S13: run a version N times on the test set; report mean and spread across repeats
def evaluate(version: str, repeats: int = 1, workers: int = 8, config=None, tag: str | None = None,
             cases: list[dict] | None = None) -> dict:
    stage, build = VERSIONS[version]
    cases = cases or load_cases(stage=stage)
    name = tag or version
    log = EVAL / "traces" / f"eval_{name}.jsonl"
    rows = []
    for rep in range(repeats):
        graph = build(config)
        with ThreadPoolExecutor(workers) as pool:
            rows += list(pool.map(lambda c: run_case(graph, name, c, rep, log), cases))
    per_rep = [summarise_rows([r for r in rows if r["repeat"] == i]) for i in range(repeats)]
    summary = summarise_rows(rows)
    spread = {k: round(statistics.pstdev([p[k] for p in per_rep]), 4)
              for k in METRICS if all(p[k] is not None for p in per_rep)} if repeats > 1 else {}
    result = {"version": name, "stage": stage, "n_cases": len(cases), "repeats": repeats,
              "summary": summary, "std_across_repeats": spread, "per_repeat": per_rep, "rows": rows}
    json.dump(result, open(EVAL / f"results_{name}.json", "w"), indent=2)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("versions", nargs="+", choices=list(VERSIONS))
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--workers", type=int, default=8)
    a = p.parse_args()
    for v in a.versions:
        r = evaluate(v, a.repeats, a.workers)
        print(v, json.dumps(r["summary"]), "std:", json.dumps(r["std_across_repeats"]))
