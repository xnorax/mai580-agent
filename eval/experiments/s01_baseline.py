"""M01 S01 experiment: five domain questions + the name test on the single-node graph."""
from langchain_core.messages import HumanMessage
from app.graph import build_single_node_graph
from eval.experiments.common import ask, grade, save, table

# M01 S01: four need private data or arithmetic, one is general knowledge
QUESTIONS = [
    ("What are the prerequisites of SE 444 at my university?", "SE 301 and CS 220.", "private data"),
    ("How many credit hours do I need to graduate in Software Engineering at my university?", "132 credit hours.", "private data"),
    ("What is the course withdrawal deadline at my university?", "End of week 10 of a regular semester.", "private data"),
    ("What is my GPA if I got A in 3 credits and B in 4?", "24/7 = 3.43", "arithmetic"),
    ("What does a software design course usually cover?", "Design principles, UML, design patterns (general knowledge; any reasonable answer).", "general"),
]


# M01 S01
def main():
    graph = build_single_node_graph()
    rows = []
    for q, ref, kind in QUESTIONS:
        r = ask(graph, q)
        g = grade(q, ref, r["answer"])
        rows.append([q, kind, g.correct, g.invented, r["answer"][:160]])
    # M01 S01: two separate runs, no memory
    graph.invoke({"messages": [HumanMessage("My name is Sara.")]})
    second = graph.invoke({"messages": [HumanMessage("What is my name?")]})["messages"][-1].content
    md = "### S01 baseline (single LLM node, LLM-graded)\n\n" + table(
        ["question", "needs", "correct", "confident but invented", "answer (start)"], rows)
    md += f"\n**Correct:** {sum(r[2] for r in rows)}/5 · **confident but invented:** {sum(r[3] for r in rows)}/5\n"
    md += f"\n**Name test** (two separate runs): \"What is my name?\" → {second[:200]}\n"
    md += "\n```mermaid\n" + graph.get_graph().draw_mermaid() + "```\n"
    save("s01", {"rows": rows, "name_test": second}, md)


if __name__ == "__main__":
    main()
