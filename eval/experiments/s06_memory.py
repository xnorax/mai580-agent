"""M02 S06 experiment: recall with no checkpointer / same thread / new thread per turn; tokens with and without trimming."""
import uuid
from app import nodes
from app.graph import build_routed_graph
from eval.experiments.common import ask, save, table

# M02 S06
TURNS = ["Hi, my name is Sara and I completed SE 301 and CS 220.",
         "Can I take SE 444?",
         "What is my name?",
         "Which courses did I tell you I completed?"]
# M02 S06
CHECKS = [None, "yes", "sara", "se 301"]


# M02 S06
def conversation(graph, same_thread: bool):
    thread = uuid.uuid4().hex
    answers = []
    for t in TURNS:
        r = ask(graph, t, thread=thread if same_thread else uuid.uuid4().hex)
        answers.append(r["answer"])
    return answers


# M02 S06
def main():
    setups = [("no checkpointer (S05)", build_routed_graph(5), True),
              ("checkpointer, same thread (S06)", build_routed_graph(6), True),
              ("checkpointer, new thread per turn (S06)", build_routed_graph(6), False)]
    rows, data = [], {}
    for name, g, same in setups:
        ans = conversation(g, same)
        data[name] = ans
        rows.append([name] + [("✓" if c and c in a.lower() else "✗") if c else "–" for a, c in zip(ans, CHECKS)])
    md = "### S06 recall across a 4-turn conversation\n\n" + table(
        ["setup", "t1 intro", "t2 SE 444 eligible", "t3 name", "t4 courses"], rows)
    # M02 S06: input tokens per turn over 15 turns, with and without trimming (window 8 messages)
    tok = {}
    for name, window in [("no trimming", 10_000), ("trim to last 8 messages", 8)]:
        nodes.MAX_MESSAGES = window
        g, thread = build_routed_graph(6), uuid.uuid4().hex
        tok[name] = [ask(g, f"Tell me about course {c}.", thread=thread)["tokens_in"]
                     for c in ["SE 201", "SE 301", "SE 310", "SE 320", "SE 330", "SE 401", "SE 410", "SE 420",
                               "SE 444", "SE 450", "SE 480", "SE 490", "SE 491", "CS 220", "CS 330"]]
    nodes.MAX_MESSAGES = 30
    md += "\n### S06 input tokens per turn (15 turns, one thread)\n\n" + table(
        ["turn"] + list(tok), [[i + 1] + [tok[k][i] for k in tok] for i in range(15)])
    md += "\n```mermaid\nxychart-beta\n  title \"Input tokens per turn\"\n  x-axis [" + ", ".join(str(i) for i in range(1, 16)) + "]\n"
    md += "".join(f"  line [{', '.join(map(str, v))}]\n" for v in tok.values()) + "```\n(lines: " + ", ".join(tok) + ")\n"
    save("s06", {"recall": data, "tokens": tok}, md)


if __name__ == "__main__":
    main()
