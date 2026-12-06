# M01 S01 – M04 S16: shared experiment helpers
"""Shared helpers for the per-stage experiments (eval/experiments/sNN_*.py).

Every experiment writes eval/results/sNN.json (raw rows) and eval/results/sNN.md (tables for the notes).
"""
import json
import statistics
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.llm import model
from app.monitor import run_traced
from app.state import Context

# M01 S01 – M04 S16 (shared)
ROOT = Path(__file__).resolve().parents[2]
# M01 S01 – M04 S16 (shared)
RESULTS = ROOT / "eval" / "results"


# M01 S01 – M04 S16 (shared)
def load(name: str) -> list[dict]:
    return [json.loads(l) for l in open(ROOT / "eval" / name) if l.strip()]


# M01 S01 – M04 S16 (shared)
def pmap(fn, items, workers: int = 8):
    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(fn, items))


# M01 S01 – M04 S16 (shared): one traced request; returns answer, tokens, latency, tool calls and the final state
def ask(graph, text: str, thread: str | None = None, user: str | None = None, on_interrupt=None, **kw) -> dict:
    thread = thread or uuid.uuid4().hex
    return run_traced(graph, {"messages": [HumanMessage(text)]}, {"configurable": {"thread_id": thread}},
                      Context(user_id=user or f"exp-{thread}"), log=None, on_interrupt=on_interrupt,
                      return_values=True, **kw)


# M01 S01–M02 S10 experiments: LLM-graded correctness and quality (labelled "LLM-rated" in the notes)
class Grade(BaseModel):
    correct: bool
    quality: int = Field(description="1 (useless or wrong) to 5 (correct, complete, concise)")
    invented: bool = Field(description="states specific facts not in the reference, with confidence")
    reason: str


grader = model.with_structured_output(Grade)


# M01 S01 – M04 S16 (shared)
def grade(question: str, reference: str, answer: str) -> Grade:
    return grader.invoke([SystemMessage(
        "Grade an academic-advisor answer against the reference. correct = agrees with the reference "
        "on every fact (or satisfies every constraint the reference lists). invented = gives specific "
        "facts (numbers, rules, course data) that are wrong or not in the reference, without hedging."),
        HumanMessage(f"QUESTION: {question}\nREFERENCE: {reference}\nANSWER: {answer}")])


# M01 S01 – M04 S16 (shared)
def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.mean(xs), 3) if xs else None


# M01 S01 – M04 S16 (shared)
def table(headers: list[str], rows: list[list]) -> str:
    out = "| " + " | ".join(headers) + " |\n|" + "---|" * len(headers) + "\n"
    for r in rows:
        out += "| " + " | ".join(str(c).replace("|", "/").replace("\n", " ") for c in r) + " |\n"
    return out


# M01 S01 – M04 S16 (shared)
def save(name: str, data, md: str) -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / f"{name}.json").write_text(json.dumps(data, indent=2, default=str))
    (RESULTS / f"{name}.md").write_text(md)
    print(md)
