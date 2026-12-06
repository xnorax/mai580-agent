"""build_graph(): all the wiring lives here.

Every stage's architecture stays buildable (M02 S10 asks for builder functions), so each stage's
test and each experiment can run the exact version it compares:

    build_single_node_graph()        M01 S01
    build_sequential_graph()         M01 S02
    build_routed_graph(stage=3..9)   M01 S03 – M02 S09 (cumulative: router, tools, loop, memory, RAG, planner)
    build_react_graph(...)           M01 S05 agent loop (+ M03 S11 approval, + M04 S14 authorization)
    build_workflow_graph(...)        M02 S10 deterministic workflow subgraph
    build_planner_graph(...)         M02 S10 planner subgraph (wraps M02 S09)
    build_graph(version, stage=16)   M02 S10 hybrid + M03 S11 + M04 S14/S15/S16 — the final system
"""
from functools import partial

from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.store.memory import InMemoryStore

from app import config as cfg
from app import guards as G
from app import nodes as N
from app import reflection as R
from app.planning import make_executor, planner, replanner, should_continue
from app.state import Context, State
from app.tools import tools_for_stage


# =====================================================================================
# M01 S01: START -> model -> END
# =====================================================================================
def build_single_node_graph():
    builder = StateGraph(State)
    builder.add_node("model", N.call_model)
    builder.add_edge(START, "model")
    builder.add_edge("model", END)
    return builder.compile()


# =====================================================================================
# M01 S02: START -> analyze -> generate -> review -> END
# =====================================================================================
def build_sequential_graph():
    builder = StateGraph(State)
    builder.add_node("analyze", N.analyze)
    builder.add_node("generate", N.generate)
    builder.add_node("review", N.review)
    builder.add_edge(START, "analyze")
    builder.add_edge("analyze", "generate")
    builder.add_edge("generate", "review")
    builder.add_edge("review", END)
    return builder.compile()


# =====================================================================================
# M01 S05 (+ M03 S11, M04 S14): the ReAct agent loop as a reusable subgraph
# =====================================================================================
def build_react_graph(tools, *, hitl: bool = False, guards: bool = False, trim: bool = True,
                      checkpointer=None):
    builder = StateGraph(State, context_schema=Context)
    builder.add_node("agent", N.make_agent(tools, trim=trim))
    # M04 S14: wrap untrusted tool output as data; handle_tool_errors turns bad arguments into a message
    builder.add_node("tools", ToolNode(tools, handle_tool_errors=True,
                                       wrap_tool_call=G.sanitize_wrapper if guards else None))
    builder.add_edge(START, "agent")
    if guards:
        # M04 S14: every tool batch passes tool_authorization first
        builder.add_node("tool_authorization", G.tool_authorization)
        builder.add_conditional_edges(
            "agent", lambda s: "tool_authorization" if getattr(s["messages"][-1], "tool_calls", None) else "__end__",
            {"tool_authorization": "tool_authorization", "__end__": END})
        targets = {"agent": "agent", "tools": "tools"} | ({"approval": "approval"} if hitl else {})
        builder.add_conditional_edges("tool_authorization",
                                      partial(G.route_after_authorization, hitl=hitl), targets)
    elif hitl:
        # M03 S11: tools_condition replaced by route_after_agent (write tools -> approval)
        builder.add_conditional_edges("agent", N.route_after_agent,
                                      {"approval": "approval", "tools": "tools", "__end__": END})
    else:
        builder.add_conditional_edges("agent", tools_condition, {"tools": "tools", "__end__": END})
    if hitl:
        # M03 S11: approval returns Command(goto=...), so declare its destinations for the diagram
        builder.add_node("approval", N.approval, destinations=("tools", "agent"))
    builder.add_edge("tools", "agent")       # M01 S05: THE edge that turns the workflow into an agent
    return builder.compile(checkpointer=checkpointer)


# M01 S05: run with a step budget; a clean message instead of GraphRecursionError
def invoke_with_budget(graph, inputs, config=None, recursion_limit: int = 12, **kwargs):
    config = {**(config or {}), "recursion_limit": recursion_limit}
    try:
        return graph.invoke(inputs, config, **kwargs)
    except GraphRecursionError:
        return {"messages": [AIMessage(N.STEP_BUDGET_MESSAGE)]}


# =====================================================================================
# M01 S03 – M02 S09: the intent-routed system, cumulative by stage
# =====================================================================================
def build_routed_graph(stage: int = 9, checkpointer=None, store=None):
    tools = tools_for_stage(stage)
    builder = StateGraph(State, context_schema=Context)      # M02 S07: context_schema (unused before S07)
    done = "remember" if stage >= 7 else END                 # M02 S07: every answer is remembered

    # M02 S07: START -> load_profile -> classify ... -> remember -> END
    if stage >= 7:
        builder.add_node("load_profile", N.load_profile)
        builder.add_node("remember", N.remember)
        builder.add_edge(START, "load_profile")
        builder.add_edge("load_profile", "classify")
        builder.add_edge("remember", END)
    else:
        builder.add_edge(START, "classify")

    # M01 S03: classifier + one answer node per intent
    builder.add_node("classify", N.classify)
    routes = {"policy": "answer_policy", "course_info": "answer_course",
              "gpa": "answer_gpa", "planning": "answer_general", "other": "answer_general"}

    # M01 S04: gpa and course_info go to the tool branch
    if stage >= 4:
        routes |= {"course_info": "agent", "gpa": "agent"}
        builder.add_node("agent", N.make_agent(tools, trim=stage >= 6))   # M02 S06: trimming
        builder.add_node("tools", ToolNode(tools, handle_tool_errors=True))
        if stage == 4:
            # M01 S04: ONE round of tools, then final_answer
            builder.add_node("final_answer", N.final_answer)
            builder.add_conditional_edges("agent", tools_condition, {"tools": "tools", "__end__": done})
            builder.add_edge("tools", "final_answer")
            builder.add_edge("final_answer", done)
        else:
            # M01 S05: close the loop (tools -> agent); final_answer removed
            builder.add_conditional_edges("agent", tools_condition, {"tools": "tools", "__end__": done})
            builder.add_edge("tools", "agent")

    # M02 S08: policy -> retrieve -> grounded_answer (workflow RAG); search_policies is in the tools (agentic RAG)
    if stage >= 8:
        routes["policy"] = "retrieve"
        builder.add_node("retrieve", N.retrieve)
        builder.add_node("grounded_answer", N.grounded_answer)
        builder.add_edge("retrieve", "grounded_answer")
        builder.add_edge("grounded_answer", done)

    # M02 S09: planning -> planner -> executor -> replanner (loop until the plan is empty)
    if stage >= 9:
        routes["planning"] = "planner"
        react_graph = build_react_graph(tools)               # the Stage 5 agent, no checkpointer
        builder.add_node("planner", planner)
        builder.add_node("executor", make_executor(react_graph))
        builder.add_node("replanner", replanner)
        builder.add_edge("planner", "executor")
        builder.add_edge("executor", "replanner")
        builder.add_conditional_edges("replanner", should_continue, {"executor": "executor", "__end__": done})

    # M01 S03: answer nodes still in use, each -> END (or -> remember from S07)
    answer_nodes = {"answer_policy": N.answer_policy, "answer_course": N.answer_course,
                    "answer_gpa": N.answer_gpa, "answer_general": N.answer_general}
    for name in set(routes.values()) & answer_nodes.keys():
        builder.add_node(name, answer_nodes[name])
        builder.add_edge(name, done)
    builder.add_conditional_edges("classify", N.route_by_intent, routes)

    # M02 S06: checkpointer (threads); M02 S07: store (users)
    return builder.compile(
        checkpointer=(checkpointer or InMemorySaver()) if stage >= 6 else None,
        store=(store or InMemoryStore()) if stage >= 7 else None,
    )


# =====================================================================================
# M02 S10: architectures as subgraphs sharing State
# =====================================================================================
def build_workflow_graph(guards: bool = False):
    """Predictable requests: policy -> workflow RAG; gpa -> fixed GPA procedure; else fixed eligibility check."""
    builder = StateGraph(State, context_schema=Context)
    builder.add_node("retrieve", N.make_retrieve(sanitize=guards))      # M04 S14: sanitized when guarded
    builder.add_node("grounded_answer", N.grounded_answer)
    builder.add_node("eligibility_workflow", N.eligibility_workflow)
    builder.add_node("gpa_workflow", N.gpa_workflow)
    builder.add_node("compose_answer", N.compose_answer)
    builder.add_conditional_edges(START, N.route_workflow,
                                  ["retrieve", "gpa_workflow", "eligibility_workflow"])
    builder.add_edge("retrieve", "grounded_answer")
    builder.add_edge("grounded_answer", END)
    builder.add_edge("eligibility_workflow", "compose_answer")
    builder.add_edge("gpa_workflow", "compose_answer")
    builder.add_edge("compose_answer", END)
    return builder.compile()


# M02 S10
def build_planner_graph(tools, *, hitl: bool = False, guards: bool = False):
    """Complex requests: the Stage 9 plan-execute-replan loop, executor = the (guarded) Stage 5 agent."""
    react_graph = build_react_graph(tools, hitl=hitl, guards=guards)
    builder = StateGraph(State, context_schema=Context)
    builder.add_node("planner", planner)
    builder.add_node("executor", make_executor(react_graph))
    builder.add_node("replanner", replanner)
    builder.add_edge(START, "planner")
    builder.add_edge("planner", "executor")
    builder.add_edge("executor", "replanner")
    builder.add_conditional_edges("replanner", should_continue, {"executor": "executor", "__end__": END})
    return builder.compile()


# =====================================================================================
# The final system. M02 S10 versions: "direct", "workflow", "agent", "hybrid".
# stage switches on later features: >=11 approval + write tools (M03 S11), >=14 guards (M04 S14),
# >=15 reflection (M04 S15). guards= / reflection= override for before/after experiments.
# config= selects a versioned config (M04 S16).
# =====================================================================================
def build_graph(version: str = "hybrid", *, stage: int = 16, config=None, checkpointer=None,
                store=None, guards: bool | None = None, reflection: bool | None = None):
    cfg.activate(config)                                      # M04 S16: build_graph(config) reads it
    tools = tools_for_stage(stage)
    hitl = stage >= 11                                        # M03 S11
    guards = (stage >= 14) if guards is None else guards      # M04 S14
    reflection = (stage >= 15) if reflection is None else reflection   # M04 S15
    reflection = reflection and version in ("agent", "hybrid")         # retries go back to the agent

    builder = StateGraph(State, context_schema=Context)
    # M04 S15: reset per-request fields (retry_count, budgets, plan, ...) at the start of every request
    builder.add_node("start_request", N.start_request)
    builder.add_edge(START, "start_request")

    # M02 S10 version 1: direct LLM (the Stage 1 baseline)
    if version == "direct":
        builder.add_node("direct_answer", N.call_model)
        builder.add_edge("start_request", "direct_answer")
        builder.add_edge("direct_answer", END)
        return builder.compile(checkpointer=checkpointer or InMemorySaver(), store=store or InMemoryStore())

    # M04 S14: input guard first; blocked requests get a safe refusal
    if guards:
        builder.add_node("input_guard", G.input_guard)
        builder.add_node("refuse", G.refuse)
        builder.add_edge("start_request", "input_guard")
        builder.add_conditional_edges("input_guard", G.route_after_input_guard,
                                      {"refuse": "refuse", "ok": "load_profile"})
        builder.add_edge("refuse", END)
    else:
        builder.add_edge("start_request", "load_profile")

    # M02 S07: long-term memory around every answer
    builder.add_node("load_profile", N.load_profile)
    builder.add_node("remember", N.remember)
    answered = "validate" if reflection else "remember"       # M04 S15: validate before responding

    # M02 S10: the architectures
    if version in ("agent", "hybrid"):
        builder.add_node("agent", build_react_graph(tools, hitl=hitl, guards=guards))
        builder.add_edge("agent", answered)
    if version in ("workflow", "hybrid"):
        builder.add_node("classify", N.classify)
        builder.add_node("workflow", build_workflow_graph(guards=guards))
        builder.add_edge("load_profile", "classify")
        builder.add_edge("workflow", answered)

    if version == "agent":
        builder.add_edge("load_profile", "agent")
    elif version == "workflow":
        builder.add_edge("classify", "workflow")
    elif version == "hybrid":
        # M02 S10: intent router (S03) then complexity router picks the cheapest architecture
        builder.add_node("classify_complexity", N.classify_complexity)
        builder.add_node("direct_answer", N.direct_answer)
        builder.add_node("planner", build_planner_graph(tools, hitl=hitl, guards=guards))
        builder.add_edge("classify", "classify_complexity")
        builder.add_conditional_edges("classify_complexity", N.route_architecture,
                                      ["direct_answer", "agent", "workflow", "planner"])
        builder.add_edge("direct_answer", answered)
        builder.add_edge("planner", answered)
    else:
        raise ValueError(f"unknown version {version!r}")

    # M04 S15: validate -> respond | add_critique -> agent (bounded) | abstain
    if reflection:
        builder.add_node("validate", R.validate)
        builder.add_node("respond", N.respond)
        builder.add_node("add_critique", R.add_critique)
        builder.add_node("abstain", R.abstain)
        builder.add_conditional_edges("validate", R.route_after_validate,
                                      ["respond", "add_critique", "abstain"])
        builder.add_edge("add_critique", "agent")
        builder.add_edge("respond", "remember")
        builder.add_edge("abstain", "remember")

    # M04 S14: output guard is the last node before the user
    if guards:
        builder.add_node("output_guard", G.output_guard)
        builder.add_edge("remember", "output_guard")
        builder.add_edge("output_guard", END)
    else:
        builder.add_edge("remember", END)

    # M02 S06 checkpointer + M02 S07 store (run.py passes SQLite versions for persistence)
    return builder.compile(checkpointer=checkpointer or InMemorySaver(), store=store or InMemoryStore())
