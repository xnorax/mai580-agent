"""M02 S07 experiment: two users x two threads; a wrong fact and its correction."""
from app.graph import build_routed_graph
from eval.experiments.common import ask, save, table


# M02 S07
def main():
    g = build_routed_graph(7)
    ask(g, "I'm in Software Engineering and I completed SE 301 and CS 220.", thread="A1", user="A")
    ask(g, "I completed MATH 101 only.", thread="B1", user="B")
    a2 = ask(g, "Which courses have I completed?", thread="A2", user="A")["answer"]
    b2 = ask(g, "Which courses have I completed?", thread="B2", user="B")["answer"]
    rows = [["A, new thread", a2[:150], "SE 301" in a2, "MATH 101" in a2],
            ["B, new thread", b2[:150], "SE 301" in b2, "MATH 101" in b2]]
    # wrong fact, then correction
    ask(g, "I also completed CS 330.", thread="A3", user="A")
    before = dict(g.store.get(("students", "A"), "profile").value)
    ask(g, "Correction: I did NOT complete CS 330. I completed CS 320 instead.", thread="A3", user="A")
    after = g.store.get(("students", "A"), "profile").value
    md = "### S07 long-term memory: two users, two threads each\n\n" + table(
        ["who", "answer", "mentions A's SE 301", "mentions B's MATH 101"], rows)
    md += f"\n**Correction test** — profile before: `{before['completed']}` → after: `{after['completed']}` " \
          f"(CS 330 removed: {'CS 330' not in after['completed']}, CS 320 added: {'CS 320' in after['completed']})\n"
    save("s07", {"rows": rows, "before": before, "after": after}, md)


if __name__ == "__main__":
    main()
