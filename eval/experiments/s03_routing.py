"""M01 S03 experiment: routing accuracy on 20 labelled requests, two sets of category descriptions."""
from collections import Counter
from langchain_core.messages import HumanMessage
from app import config
from app.nodes import classify
from eval.experiments.common import load, pmap, save, table

# M01 S03: the starter's short descriptions vs the tuned descriptions in config/v001.json
SHORT = {"policy": "university rules", "course_info": "a specific course", "gpa": "grade calculations",
         "planning": "choosing future courses", "other": "anything else"}


# M01 S03
def run(descriptions):
    config.activate({**config.load("v001"), "router_descriptions": descriptions})
    cases = load("routing.jsonl")
    preds = pmap(lambda c: classify({"messages": [HumanMessage(c["input"])]})["intent"], cases)
    return cases, preds


# M01 S03
def main():
    md, data = "### S03 routing accuracy (20 labelled requests, eval/routing.jsonl)\n\n", {}
    for name, desc in [("short (starter)", SHORT), ("tuned (config v001)", config.load("v001")["router_descriptions"])]:
        cases, preds = run(desc)
        acc = sum(p == c["intent"] for p, c in zip(preds, cases)) / len(cases)
        conf = Counter((c["intent"], p) for p, c in zip(preds, cases) if p != c["intent"])
        data[name] = {"accuracy": acc, "preds": preds}
        md += f"**{name}: accuracy {acc:.0%}**\n\n"
        md += table(["true", "predicted", "count"], [[t, p, n] for (t, p), n in conf.most_common()]) if conf else "no confusions\n"
        md += "\n"
    config.activate()
    save("s03", data, md)


if __name__ == "__main__":
    main()
