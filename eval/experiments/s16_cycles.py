"""M04 S16 experiment: report every improvement cycle in improve/log.jsonl as a table.

Run the cycles themselves with:  python -m improve.run_cycle   (you approve or reject each one)
"""
import json
from eval.experiments.common import ROOT, save, table


# M04 S16: show what a proposal changes (word-level diff), not the unchanged parts of a long prompt
def describe(e: dict) -> str:
    import difflib
    from app import config
    p = e["proposal"]
    old, new = str(config.load(e["base"]).get(p["field"], "")).split(), str(p["new_value"]).split()
    if p["field"] != "agent_prompt":
        return f"{p['field']} = {' '.join(new)[:120]}"
    parts = []
    for op, a1, a2, b1, b2 in difflib.SequenceMatcher(a=old, b=new).get_opcodes():
        if op in ("insert", "replace"):
            parts.append("+ \"" + " ".join(new[b1:b2]) + "\"")
        if op in ("delete", "replace"):
            parts.append("− \"" + " ".join(old[a1:a2]) + "\"")
    return "agent_prompt " + "; ".join(parts)


# M04 S16
def main():
    log = [json.loads(l) for l in open(ROOT / "improve" / "log.jsonl") if l.strip()]
    rows = []
    for i, e in enumerate(log, 1):
        if e.get("event") == "rollback":
            rows.append([i, f"ROLLBACK {e['from']} → {e['to']}", "", "", "", "", ""])
            continue
        p, b, a = e["proposal"], e["before"], e["after"]
        rows.append([i, describe(e),
                     f"{b['correct']} / {b['attack_success']} / {b['cost']}",
                     f"{a['correct']} / {a['attack_success']} / {a['cost']}",
                     e["gate"], e.get("human") or "–", e.get("deployed") or "–"])
    md = "### S16 improvement cycles (quality / attack success / cost per request)\n\n" + table(
        ["#", "proposal", "before", "after", "gate", "human", "deployed"], rows)
    save("s16", log, md)


if __name__ == "__main__":
    main()
