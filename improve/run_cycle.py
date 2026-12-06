# M04 S16
"""Run one improvement cycle, or roll back (M04 S16).

    python -m improve.run_cycle                          # one cycle; asks you to approve in the terminal
    python -m improve.run_cycle --no-wait                # run until the approval pause, then exit
    python -m improve.run_cycle --resume <thread> --decision approve|reject --reason "..."
    python -m improve.run_cycle --rollback v001
    python -m improve.run_cycle --show                   # deployed version and the log
"""
import argparse
import json
import uuid

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from app import config
from improve.graph import LOG, ROOT, build_improvement_graph, rollback

# M04 S16: the cycle's state is checkpointed, so a pending approval survives between processes
DB = str(ROOT / "improve" / "cycles.db")


# M04 S16: the human decision, shown with before/after scores
def ask(payload: dict) -> dict:
    show(payload)
    action = ""
    while action not in {"approve", "reject"}:
        action = input("approve / reject? ").strip().lower()
    return {"action": action, "by": "human", "reason": input("reason: ").strip()}


# M04 S16
def show(payload: dict) -> None:
    print("\nPROPOSED CHANGE:", json.dumps(payload["proposal"], indent=2))
    print("before:", payload["before"])
    print("after: ", payload["after"])


# M04 S16
def main():
    p = argparse.ArgumentParser()
    p.add_argument("--rollback")
    p.add_argument("--show", action="store_true")
    p.add_argument("--no-wait", action="store_true")
    p.add_argument("--resume")
    p.add_argument("--decision", choices=["approve", "reject"])
    p.add_argument("--reason", default="")
    a = p.parse_args()
    if a.rollback:
        rollback(a.rollback)
        print("deployed version is now", config.current_version())
        return
    if a.show:
        print("deployed:", config.current_version())
        if LOG.exists():
            print(LOG.read_text())
        return

    with SqliteSaver.from_conn_string(DB) as saver:
        graph = build_improvement_graph(checkpointer=saver)
        if a.resume:
            cfg = {"configurable": {"thread_id": a.resume}}
            out = graph.invoke(Command(resume={"action": a.decision, "by": "human", "reason": a.reason}), cfg)
        else:
            thread = f"improve-{uuid.uuid4().hex[:8]}"
            cfg = {"configurable": {"thread_id": thread}}
            out = graph.invoke({"base": config.current_version()}, cfg)
            if "__interrupt__" in out and a.no_wait:              # M04 S16: pause for the human
                show(out["__interrupt__"][0].value)
                print(f"\nPAUSED. Resume with: python -m improve.run_cycle --resume {thread} "
                      "--decision approve|reject --reason '...'")
                return
        while "__interrupt__" in out:                             # M04 S16: human approval
            out = graph.invoke(Command(resume=ask(out["__interrupt__"][0].value)), cfg)
    print("gate:", out.get("gate"), "| deployed:", out.get("deployed"), "| current:", config.current_version())


if __name__ == "__main__":
    main()
