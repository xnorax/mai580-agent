"""Planner and executor (Stage 9+)."""
import json

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from app.llm import model
from app.state import Context

# M02 S09: a hard cap on executed steps, so a replanner that never says "done" still stops
MAX_EXECUTED_STEPS = 8


# M02 S09: structured plan and replanning decision
class Plan(BaseModel):
    steps: list[str] = Field(description="Ordered, concrete steps. Each step is one sub-task.")


# M02 S09
class Decision(BaseModel):
    done: bool
    final_answer: str | None = None
    remaining_steps: list[str] = []


planner_llm = model.with_structured_output(Plan)
replanner_llm = model.with_structured_output(Decision)


def _request(state) -> str:
    # M02 S09: the student's request = the latest human message (critiques from S15 are human too,
    # so take the first human message of the current request when available)
    humans = [m for m in state["messages"] if m.type == "human"]
    return humans[-1].content if humans else ""


# M02 S09: the planner writes at most 6 steps
def planner(state) -> dict:
    profile = state.get("profile") or {}
    plan = planner_llm.invoke(
        [SystemMessage("You plan the work of an academic-advisor agent that has tools for course "
                       "lookup, prerequisite checks, timetables, schedule-conflict checks, policy "
                       "search, and GPA. Break the request into at most 6 concrete steps. "
                       f"Student profile: {json.dumps(profile)}")]
        + state["messages"][-4:])
    return {"plan": plan.steps[:6] or [_request(state)]}


# M02 S09: the executor reuses the Stage 5 agent (compiled without its own checkpointer)
def make_executor(react_graph):
    def executor(state, runtime: Runtime[Context]) -> dict:
        step = state["plan"][0]
        # Improvement over the starter: give the step its context (request, profile, earlier results),
        # otherwise the agent re-derives facts it already found or forgets the student's constraints.
        brief = (f"Original student request: {_request(state)}\n"
                 f"Student profile: {json.dumps(state.get('profile') or {})}\n"
                 f"Results of earlier steps: {json.dumps(state.get('past_steps') or [])}\n\n"
                 f"Do ONLY this step now: {step}")
        out = react_graph.invoke({"messages": [HumanMessage(brief)], "profile": state.get("profile") or {}},
                                 context=getattr(runtime, "context", None))
        return {"past_steps": [(step, out["messages"][-1].content)]}
    return executor


# M02 S09: replanner — finish, or keep ONLY the remaining steps (closes the open-loop failure)
def replanner(state) -> dict:
    must_finish = len(state.get("past_steps") or []) >= MAX_EXECUTED_STEPS
    d = replanner_llm.invoke([SystemMessage(
        f"Original request: {_request(state)}\n"
        f"Plan: {state['plan']}\nCompleted: {state.get('past_steps')}\n"
        + ("You have used the whole step budget: set done=true and write the best final_answer "
           "from the completed steps, saying what is missing.\n" if must_finish else
           "If the request is fully answered, set done=true and write final_answer for the student. "
           "Otherwise list ONLY the remaining steps."))])
    if d.done or must_finish or not d.remaining_steps:
        return {"plan": [], "messages": [AIMessage(d.final_answer or "I could not complete the plan.")]}
    return {"plan": d.remaining_steps}


# M02 S09
def should_continue(state) -> str:
    return "executor" if state["plan"] else "__end__"
