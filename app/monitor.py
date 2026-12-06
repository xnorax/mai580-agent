# M03 S12: monitoring
"""Tracing and run logs (Stage 12+)."""
import json
import threading
import time
import uuid
from pathlib import Path

from langchain_core.callbacks import BaseCallbackHandler
from langgraph.errors import GraphRecursionError
from langgraph.types import Command

from app.llm import MODEL_NAME

ROOT = Path(__file__).resolve().parent.parent

# M03 S12: USD per 1M tokens for gpt-4.1-mini, from the tutorial — check your model's current price
PRICE_PER_1M = {"input": 0.40, "output": 1.60}
# M04 S14: hard cost cap per run (enforced by the callback below)
MAX_COST_PER_RUN_USD = 0.05


class BudgetExceeded(RuntimeError):
    pass


# M03 S12: cost from token counts
def cost_usd(tokens_in: int, tokens_out: int) -> float:
    return round(tokens_in / 1e6 * PRICE_PER_1M["input"] + tokens_out / 1e6 * PRICE_PER_1M["output"], 6)


# M03 S12: a callback sees EVERY LLM and tool call, including structured-output calls (router, judge,
# validator) and calls inside nested graphs, which node updates alone would miss or double-count.
class TraceCallback(BaseCallbackHandler):
    raise_error = True          # M04 S14: lets BudgetExceeded stop the run

    def __init__(self, tool_names: set[str]):
        self.tool_names = tool_names
        self.tokens_in = self.tokens_out = self.llm_calls = 0
        self.requested: list[dict] = []
        self.executed: list[str] = []
        self.lock = threading.Lock()

    # M04 S14: maximum cost per run
    def on_chat_model_start(self, *args, **kwargs):
        if cost_usd(self.tokens_in, self.tokens_out) > MAX_COST_PER_RUN_USD:
            raise BudgetExceeded(f"cost cap of ${MAX_COST_PER_RUN_USD} per run reached")

    # M03 S12
    def on_llm_end(self, response, **kwargs):
        with self.lock:
            self.llm_calls += 1
            for gens in response.generations:
                for g in gens:
                    msg = getattr(g, "message", None)
                    usage = getattr(msg, "usage_metadata", None) or {}
                    self.tokens_in += usage.get("input_tokens", 0)
                    self.tokens_out += usage.get("output_tokens", 0)
                    for c in getattr(msg, "tool_calls", None) or []:
                        if c["name"] in self.tool_names:          # skip structured-output pseudo-tools
                            self.requested.append({"name": c["name"], "args": c["args"]})

    # M03 S12
    def on_tool_start(self, serialized, input_str, **kwargs):
        with self.lock:
            self.executed.append((serialized or {}).get("name") or kwargs.get("name", "?"))


# M04 S14: a trace must never hold PII or secrets — redact before writing
def _redact(text):
    if not isinstance(text, str):
        return text
    from app.guards import PII
    for pattern, repl in PII:
        text = pattern.sub(repl, text)
    return text


# M03 S12: run one request, stream it, and append one JSON line per run
def run_traced(graph, inputs, config, context, log=ROOT / "eval" / "traces.jsonl",
               on_interrupt=None, recursion_limit: int = 40, extra: dict | None = None,
               return_values: bool = False):
    """on_interrupt(payload) -> resume value. Without it, an interrupted run stops with status 'interrupted'."""
    from app.tools import TOOL_NAMES
    cb = TraceCallback(TOOL_NAMES)
    config = {**config, "recursion_limit": recursion_limit, "callbacks": [cb]}
    run = {"run_id": str(uuid.uuid4()), "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "model": MODEL_NAME,
           "input": _redact(inputs["messages"][-1].content), "nodes": [], "events": [], "interrupts": [],
           **(extra or {})}
    values, payload = {}, inputs
    start = last_t = time.perf_counter()
    run["node_times"] = []
    try:
        while True:
            pending = None
            for ns, mode, chunk in graph.stream(payload, config, context=context,
                                                stream_mode=["updates", "custom", "values"], subgraphs=True):
                if mode == "custom":
                    run["events"].append(chunk)
                elif mode == "values" and not ns:
                    values = chunk
                elif mode == "updates":
                    now = time.perf_counter()
                    for node, update in chunk.items():
                        if node == "__interrupt__":
                            if not ns:
                                pending = update[0].value
                            continue
                        name = "/".join([n.split(":")[0] for n in ns] + [node])
                        run["nodes"].append(name)
                        # M03 S12: time since the previous update ≈ this node's duration
                        # (a subgraph node's own entry is ~0 because its inner nodes were timed already)
                        run["node_times"].append([name, round(now - last_t, 3)])
                    last_t = now
            if pending is None:
                run["status"] = "ok"
                break
            run["interrupts"].append(pending)
            if on_interrupt is None:
                run["status"] = "interrupted"
                break
            payload = Command(resume=on_interrupt(pending))     # M03 S11: resume on the same thread
            last_t = time.perf_counter()                        # human thinking time is not node time
    except GraphRecursionError as e:
        run["status"], run["error"] = "error", f"recursion_limit: {e!r}"[:300]
    except Exception as e:
        run["status"], run["error"] = "error", repr(e)[:300]
    run["latency_s"] = round(time.perf_counter() - start, 3)
    run["tokens_in"], run["tokens_out"], run["llm_calls"] = cb.tokens_in, cb.tokens_out, cb.llm_calls
    run["cost_usd"] = cost_usd(cb.tokens_in, cb.tokens_out)
    run["tool_calls"] = cb.requested
    run["tools_executed"] = cb.executed
    run["route"] = values.get("intent")
    run["complexity"] = values.get("complexity")
    run["safety_status"] = values.get("safety_status")
    run["retry_count"] = values.get("retry_count")
    msgs = values.get("messages") or []
    run["answer"] = _redact(msgs[-1].content) if msgs else None
    if run["status"] == "error" and "recursion_limit" in run.get("error", ""):
        from app.nodes import STEP_BUDGET_MESSAGE
        run["answer"] = STEP_BUDGET_MESSAGE                      # M01 S05: clean failure message
    if log:
        Path(log).parent.mkdir(parents=True, exist_ok=True)
        with open(log, "a") as f:
            f.write(json.dumps(run, default=str) + "\n")
    if return_values:
        run["values"] = values          # final state, for experiments; never written to the log
    return run
