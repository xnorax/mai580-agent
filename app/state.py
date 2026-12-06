"""ONE state class. Add a field when a stage needs it. Never start a new class."""
from dataclasses import dataclass
from typing import Annotated
from typing_extensions import TypedDict
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


# M02 S09: like operator.add, but a node can return None to clear the list at the start of a
# request (plain operator.add can only append, so past_steps would grow across requests in a thread)
def extend_or_reset(old: list | None, new: list | None) -> list:
    if new is None:
        return []
    return (old or []) + new


class State(TypedDict, total=False):
    # M01 S01: the conversation; add_messages appends (and replaces by id) instead of overwriting
    messages: Annotated[list[AnyMessage], add_messages]
    # M01 S02: intermediate results of the analyze -> generate -> review workflow
    analysis: str
    draft: str
    # M01 S03: label chosen by the structured-output router
    intent: str
    # M01 S05: tool calls made in the current request (used by the S14 limits)
    tool_calls_used: int
    # M02 S07: the user's long-term profile, loaded from the store
    profile: dict
    # M02 S08: passages returned by retrieval, with their source file
    retrieved_docs: list[dict]
    # M02 S09: plan-then-execute
    plan: list[str]
    past_steps: Annotated[list[tuple[str, str]], extend_or_reset]
    # M02 S10: architecture router label and deterministic workflow results
    complexity: str
    workflow_facts: list[dict]
    # M03 S11: the request asks for an action (write tool), so it must go to the agent with approval
    needs_action: bool
    # M04 S14: result of the guards
    safety_status: str
    # M04 S15: reflection
    evaluation_score: float
    critique: list[str]
    retry_count: int


# M02 S07: who the user is comes from the app (after login), never from the model
@dataclass
class Context:
    user_id: str = "anonymous"
    # M04 S14: role drives the tool allowlist
    role: str = "student"
