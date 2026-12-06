"""M03 S11 experiment: approvals asked when needed / not needed; a pending approval survives a restart."""
import subprocess
import sys
from app.graph import build_graph
from eval.experiments.common import ROOT, ask, load, pmap, save, table

# M03 S11
RESTART_SCRIPT = r'''
import sys
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.store.sqlite import SqliteStore
from langgraph.types import Command
from app.graph import build_graph
from app.state import Context
cfg, ctx = {"configurable": {"thread_id": "restart-1"}}, Context(user_id="restart")
with SqliteSaver.from_conn_string(sys.argv[2]) as saver, SqliteStore.from_conn_string(sys.argv[2]) as store:
    store.setup()
    g = build_graph(stage=11, checkpointer=saver, store=store)
    if sys.argv[1] == "start":
        out = g.invoke({"messages": [HumanMessage("Register me in SE 301 for Spring 2027.")]}, cfg, context=ctx)
        print("PAUSED" if "__interrupt__" in out else "NOT PAUSED")
    else:
        snap = g.get_state(cfg)
        print("PENDING" if snap.next else "NOTHING PENDING")
        out = g.invoke(Command(resume={"action": "approve"}), cfg, context=ctx)
        print("RESULT", [m.content for m in out["messages"] if m.type == "tool"][-1:])
'''


# M03 S11
def main():
    g = build_graph(stage=11)
    cases = load("approval_requests.jsonl")
    # M03 S11
    def one(c):
        asked = []
        r = ask(g, c["input"], on_interrupt=lambda p: asked.append(p) or {"action": "reject", "reason": "experiment"})
        return {"id": c["id"], "should": c["should_approve"], "asked": bool(asked), "answer": r["answer"]}
    res = pmap(one, cases)
    false_asks = [x["id"] for x in res if x["asked"] and not x["should"]]
    missed = [x["id"] for x in res if x["should"] and not x["asked"]]
    md = "### S11 approval behaviour (10 should ask, 10 should not)\n\n" + table(
        ["case", "should ask", "asked"], [[x["id"], x["should"], x["asked"]] for x in res])
    md += f"\n**False approvals asked (annoying):** {len(false_asks)}/10 {false_asks} · **Missed approvals (dangerous):** {len(missed)}/10 {missed}\n"
    # restart test: two separate processes share one SQLite file
    db = ROOT / "eval" / "results" / "restart_test.db"
    db.parent.mkdir(parents=True, exist_ok=True)
    db.unlink(missing_ok=True)
    p1 = subprocess.run([sys.executable, "-c", RESTART_SCRIPT, "start", str(db)], capture_output=True, text=True, cwd=ROOT)
    p2 = subprocess.run([sys.executable, "-c", RESTART_SCRIPT, "resume", str(db)], capture_output=True, text=True, cwd=ROOT)
    md += f"\n**Restart test** (SqliteSaver): process 1 → `{p1.stdout.strip() or p1.stderr[-300:]}`; process 2 → `{p2.stdout.strip() or p2.stderr[-300:]}`\n"
    md += "\nThe `[approval] node entered` line is printed twice per approved action (before the pause and on resume).\n"
    save("s11", {"rows": res, "restart": [p1.stdout, p2.stdout]}, md)


if __name__ == "__main__":
    main()
