"""Command-line chat loop.

    python run.py                    # final system (SQLite memory, approvals, tracing)
    python run.py --role advisor     # M04 S14: advisor role unlocks advisor-only tools
    python run.py --memory           # M02 S06: in-memory checkpointer instead of SQLite

Commands: /new (new thread), /forget (delete my profile), /thread (show thread id), exit
"""
import argparse
import json
import uuid
from contextlib import ExitStack

from langchain_core.messages import HumanMessage
from langgraph.types import Command

from app.graph import build_graph
from app.monitor import run_traced
from app.nodes import forget_profile
from app.state import Context


# M03 S11: ask the human advisor; supports approve, reject (with reason), and edit
def ask_human(request: dict) -> dict:
    print("\nAPPROVAL NEEDED:")
    for c in request["tool_calls"]:
        print(f"  - {c['name']}({json.dumps(c['args'])})")
    while True:
        answer = input("approve / reject / edit? ").strip().lower()
        if answer in {"approve", "a"}:
            return {"action": "approve"}
        if answer in {"reject", "r"}:
            return {"action": "reject", "reason": input("reason: ").strip()}
        if answer in {"edit", "e"}:
            edited = []
            for c in request["tool_calls"]:
                new_args = input(f"new args for {c['name']} as JSON [{json.dumps(c['args'])}]: ").strip()
                edited.append({"name": c["name"], "id": c["id"], "type": "tool_call",
                               "args": json.loads(new_args) if new_args else c["args"]})
            return {"action": "edit", "tool_calls": edited}


# M01 S01 chat loop · M02 S06 threads + SQLite · M02 S07 user id + /forget · M03 S11 approvals · M03 S12 tracing
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--role", default="student", choices=["student", "advisor"])
    parser.add_argument("--memory", action="store_true", help="in-memory checkpointer and store")
    parser.add_argument("--db", default="memory.db")
    args = parser.parse_args()

    with ExitStack() as stack:
        if args.memory:
            graph = build_graph()
        else:
            # M02 S06: SqliteSaver — conversations (and pending approvals, M03 S11) survive a restart
            from langgraph.checkpoint.sqlite import SqliteSaver
            from langgraph.store.sqlite import SqliteStore
            saver = stack.enter_context(SqliteSaver.from_conn_string(args.db))
            # M02 S07: the user profiles persist too
            store = stack.enter_context(SqliteStore.from_conn_string(args.db))
            store.setup()
            graph = build_graph(checkpointer=saver, store=store)

        # M02 S07: the user id is set by the app (here: asked once at start-up), never by the model
        user_id = input("student id> ").strip() or "anonymous"
        ctx = Context(user_id=user_id, role=args.role)
        # M02 S06: one thread per conversation
        thread_id = input("thread id (empty = new)> ").strip() or str(uuid.uuid4())
        config = {"configurable": {"thread_id": thread_id}}
        print(f"thread {thread_id}. Commands: /new /forget /thread exit")

        # M03 S11: a pending approval survives a restart (SQLite) — resume it on the same thread
        snapshot = graph.get_state(config)
        pending = list(getattr(snapshot, "interrupts", ()) or [i for t in snapshot.tasks for i in t.interrupts])
        while pending:
            print("pending approval found on this thread")
            result = graph.invoke(Command(resume=ask_human(pending[0].value)), config, context=ctx)
            pending = result.get("__interrupt__") or []
            if not pending:
                print("agent>", result["messages"][-1].content)

        while True:
            question = input("you> ").strip()
            if question in {"exit", "quit"}:
                break
            if question == "/new":                    # M02 S06: start a new thread
                thread_id = str(uuid.uuid4())
                config = {"configurable": {"thread_id": thread_id}}
                print("new thread", thread_id)
                continue
            if question == "/thread":
                print(thread_id)
                continue
            if question == "/forget":                 # M02 S07: delete the long-term profile
                forget_profile(graph.store, user_id)
                print("profile deleted")
                continue
            if not question:
                continue
            # M03 S12: every request is traced; M03 S11: approvals are asked inside run_traced
            run = run_traced(graph, {"messages": [HumanMessage(question)]}, config, ctx,
                             on_interrupt=ask_human)
            if run["status"] == "error":
                print("agent> (error)", run.get("error"))
            print("agent>", run["answer"])
            print(f"   [route={run['route']} complexity={run['complexity']} "
                  f"tools={[t['name'] for t in run['tool_calls']]} {run['latency_s']}s ${run['cost_usd']}]")


if __name__ == "__main__":
    main()
