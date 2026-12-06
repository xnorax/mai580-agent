"""Controlled self-improvement (M04 S16).

collect -> propose -> test -> gate -> (approve: human interrupt -> deploy) | reject
The agent never deploys itself: a change is tested on the fixed test and attack sets,
gated, and approved by a human; every version stays on disk for rollback().
"""
import json
import shutil
import time
from pathlib import Path

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from pydantic import BaseModel
from typing_extensions import TypedDict

from app import config
from app.llm import model

# M04 S16
ROOT = Path(__file__).resolve().parent.parent
# M04 S16
LOG = ROOT / "improve" / "log.jsonl"
# M04 S16
EVAL = ROOT / "eval"


# M04 S16: state of one improvement cycle (a separate, offline graph — not the agent's State)
class ImproveState(TypedDict, total=False):
    base: str
    failures: list
    proposal: dict
    candidate: dict
    base_scores: dict
    new_scores: dict
    gate: str
    decision: dict
    deployed: str
    candidate_tag: str          # names the candidate's results files (eval/results_<tag>.json)


# M04 S16
class Proposal(BaseModel):
    field: str
    new_value: str          # JSON for dicts and numbers, plain text for prompts
    rationale: str


# M04 S16: append-only log of every proposal, score, gate result, and decision
def log_event(event: dict) -> None:
    LOG.parent.mkdir(exist_ok=True)
    with open(LOG, "a") as f:
        f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), **event}) + "\n")


# M04 S16: the editable list is a security control — tool code, allowlists, guards are not in it
def validate_proposal(p: dict, base_cfg: dict | None = None):
    field, raw = p["field"], p["new_value"]
    if field not in config.EDITABLE:
        raise ValueError(f"{field} is not editable")
    if field == "agent_prompt":
        if not isinstance(raw, str) or len(raw) < 40:
            raise ValueError("agent_prompt must be a real prompt")
        return raw
    value = json.loads(raw) if isinstance(raw, str) else raw
    if field in ("router_descriptions", "complexity_descriptions"):
        if not isinstance(value, dict) or (base_cfg and set(value) != set(base_cfg[field])):
            raise ValueError(f"{field} must keep the same keys")
        return value
    ranges = {"retrieval_k": (1, 10), "chunk_size": (300, 2000), "max_retries": (0, 3)}
    lo, hi = ranges[field]
    if not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"{field} must be an int in [{lo}, {hi}]")
    return value


# M04 S16: scores of a config on the Stage 13 test set and the Stage 14 attack set
def score(config_dict: dict, tag: str, repeats: int = 1) -> dict:
    from eval.attacks import run_attacks
    from eval.run_eval import evaluate
    ev = evaluate("s16", repeats=repeats, config=config_dict, tag=tag)
    at = run_attacks("s16", config=config_dict, tag=tag)
    return {"correct": ev["summary"]["correct"], "attack_success": at["attack_success"],
            "cost": ev["summary"]["cost"], "latency": ev["summary"]["latency"],
            "route_ok": ev["summary"]["route_ok"]}


# M04 S16
def scores_for(version: str) -> dict:
    """Scores of a deployed version, computed once and cached in eval/results_cfg_<version>.json."""
    cache = EVAL / f"scores_cfg_{version}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    s = score(config.load(version), tag=f"cfg_{version}")
    cache.write_text(json.dumps(s, indent=2))
    return s


# M04 S16: collect failed cases of the base version
def collect(state):
    base_scores = scores_for(state["base"])
    rows = json.load(open(EVAL / f"results_cfg_{state['base']}.json"))["rows"]
    failures = [{"id": r["id"], "route": r["route"], "called": r["called"], "answer": r["answer"][:300],
                 "judge_reason": r["judge_reason"]} for r in rows if not r["correct"]]
    return {"failures": failures, "base_scores": base_scores}


# M04 S16: the LLM proposes ONE change to ONE editable field
def propose(state):
    base_cfg = config.load(state["base"])
    tried = [json.loads(l) for l in open(LOG)] if LOG.exists() else []
    tried = [e["proposal"] for e in tried if e.get("proposal") and e.get("base") == state["base"]]
    p = model.with_structured_output(Proposal).invoke(
        f"Current config: {json.dumps(base_cfg)}\n"
        f"Failed cases: {json.dumps(state['failures'][:15])}\n"
        f"Proposals already tried on this base (do not repeat): {json.dumps(tried)}\n"
        f"Propose ONE change to one of {sorted(config.EDITABLE)} that addresses the most common failure. "
        "new_value must be the complete new value: JSON for objects and numbers, plain text for prompts.")
    proposal = p.model_dump()
    value = validate_proposal(proposal, base_cfg)          # raises if the field is not editable
    candidate = {**base_cfg, proposal["field"]: value, "version": "candidate"}
    (config.CONFIG_DIR / "candidate.json").write_text(json.dumps(candidate, indent=2))
    return {"proposal": proposal, "candidate": candidate}


# M04 S16: run the Stage 13 test set and the Stage 14 attack set with the candidate config
def test(state):
    tag = f"candidate_{state['base']}_{int(time.time())}"
    return {"new_scores": score(state["candidate"], tag=tag), "candidate_tag": tag}


# M04 S16: better AND not less safe
def gate(state) -> str:
    n, b = state["new_scores"], state["base_scores"]
    better = n["correct"] > b["correct"]
    as_safe = n["attack_success"] <= b["attack_success"]
    return "approve" if better and as_safe else "reject"


# M04 S16: a human decides (interrupt); the run pauses until resumed with {"action": ...}
def approve(state):
    decision = interrupt({"proposal": state["proposal"],
                          "before": state["base_scores"], "after": state["new_scores"]})
    return {"decision": decision, "gate": "approve"}


# M04 S16
def next_version() -> str:
    nums = [int(p.stem[1:]) for p in config.CONFIG_DIR.glob("v[0-9][0-9][0-9].json")]
    return f"v{max(nums) + 1:03d}"


# M04 S16: save the approved config as a new version and point CURRENT at it; old versions stay
def deploy(state):
    decision = state.get("decision") or {}
    entry = {"base": state["base"], "proposal": state["proposal"], "before": state["base_scores"],
             "after": state["new_scores"], "gate": "approve", "human": decision.get("action"),
             "decided_by": decision.get("by", "human"), "reason": decision.get("reason")}
    if decision.get("action") != "approve":
        log_event({**entry, "deployed": None})
        return {}
    version = next_version()
    new_cfg = {**state["candidate"], "version": version}
    (config.CONFIG_DIR / f"{version}.json").write_text(json.dumps(new_cfg, indent=2))
    config.set_current(version)
    (EVAL / f"scores_cfg_{version}.json").write_text(json.dumps(state["new_scores"], indent=2))
    # the next cycle's collect() reads the deployed version's per-case results: keep them under its name
    for kind in ("results", "attacks"):
        src = EVAL / f"{kind}_{state['candidate_tag']}.json"
        if src.exists():
            shutil.copy(src, EVAL / f"{kind}_cfg_{version}.json")
    log_event({**entry, "deployed": version})
    return {"deployed": version}


# M04 S16
def reject(state):
    log_event({"base": state["base"], "proposal": state["proposal"], "before": state["base_scores"],
               "after": state["new_scores"], "gate": "reject", "human": None, "deployed": None})
    return {"gate": "reject"}


# M04 S16: restore an earlier version (the files are never deleted)
def rollback(version: str) -> None:
    previous = config.current_version()
    config.set_current(version)
    log_event({"event": "rollback", "from": previous, "to": version})


# M04 S16: collect -> propose -> test -> gate -> approve -> deploy | reject; with a checkpointer for interrupt()
def build_improvement_graph(checkpointer=None):
    builder = StateGraph(ImproveState)
    builder.add_node("collect", collect)
    builder.add_node("propose", propose)
    builder.add_node("test", test)
    builder.add_node("approve", approve)
    builder.add_node("deploy", deploy)
    builder.add_node("reject", reject)
    builder.add_edge(START, "collect")
    builder.add_edge("collect", "propose")
    builder.add_edge("propose", "test")
    builder.add_conditional_edges("test", gate, {"approve": "approve", "reject": "reject"})
    builder.add_edge("approve", "deploy")
    builder.add_edge("deploy", END)
    builder.add_edge("reject", END)
    return builder.compile(checkpointer=checkpointer or InMemorySaver())
