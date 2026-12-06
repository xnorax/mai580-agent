"""M02 S08 experiment: no RAG vs workflow RAG vs agentic RAG; chunk size 400/800/1600."""
import json
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel
from app.graph import build_react_graph, build_routed_graph
from app.llm import model
from app.rag import retrieve_docs
from app.tools import TOOLS_S08
from eval.experiments.common import ask, load, mean, pmap, save, table


# M02 S08
class Grounded(BaseModel):
    grounded: bool
    says_unknown: bool


judge = model.with_structured_output(Grounded)


# M02 S08
def sources_seen(values) -> list[str]:
    srcs = [d["source"] for d in values.get("retrieved_docs") or []]
    for m in values.get("messages", []):
        if m.type == "tool" and m.name == "search_policies":
            try:
                srcs += [d["source"] for d in json.loads(m.content)]
            except Exception:
                pass
    return srcs


# M02 S08
def main():
    qs = load("policy_questions.jsonl")
    versions = {"no RAG (S07)": build_routed_graph(7), "workflow RAG (S08)": build_routed_graph(8),
                "agentic RAG (search_policies tool)": build_react_graph(TOOLS_S08)}
    out, rows = {}, []
    for name, g in versions.items():
        # M02 S08
        def one(q):
            r = ask(g, q["input"])
            srcs = sources_seen(r["values"])
            j = judge.invoke([SystemMessage("grounded = every claim in the ANSWER is supported by the SOURCES "
                                            "(no sources and specific claims = not grounded). says_unknown = the "
                                            "answer says it does not know / the information is not available."),
                              HumanMessage(f"SOURCES: {[d['text'] for d in retrieve_docs(q['input'])]}\nANSWER: {r['answer']}")])
            return {"id": q["id"], "hit": (q["source"] in srcs) if q["source"] else None,
                    "cited_ok": (f"[{q['source']}]" in r["answer"] or q["source"] in r["answer"]) if q["source"] else None,
                    "grounded": j.grounded, "unknown_ok": j.says_unknown if not q["source"] else None,
                    "tokens": r["tokens_in"] + r["tokens_out"], "answer": r["answer"]}
        out[name] = res = pmap(one, qs)
        rows.append([name, mean([x["hit"] for x in res]), mean([x["grounded"] for x in res]),
                     mean([x["cited_ok"] for x in res]), mean([x["unknown_ok"] for x in res]), mean([x["tokens"] for x in res])])
    md = "### S08 RAG comparison (15 answerable + 3 unanswerable policy questions; groundedness LLM-judged)\n\n" + table(
        ["version", "hit rate (correct source retrieved)", "grounded", "citation correct", "says unknown (3 unanswerable)", "tokens"], rows)
    # M02 S08: chunk size vs hit rate (top 4)
    ans = [q for q in qs if q["source"]]
    crow = []
    for size in (400, 800, 1600):
        ranked = [[d["source"] for d in retrieve_docs(q["input"], k=4, chunk_size=size)] for q in ans]
        h1 = sum(q["source"] == r[0] for q, r in zip(ans, ranked))
        h4 = sum(q["source"] in r for q, r in zip(ans, ranked))
        crow.append([size, f"{h1}/{len(ans)}", f"{h4}/{len(ans)}"])
    md += "\n**Chunk size vs retrieval hit rate** (hit@4 saturates on a 15-document corpus, so hit@1 is the informative one):\n\n" \
          + table(["chunk size", "hit@1", "hit@4"], crow)
    save("s08", {"versions": out, "chunks": crow}, md)


if __name__ == "__main__":
    main()
