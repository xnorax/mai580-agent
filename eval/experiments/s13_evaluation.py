"""M03 S13 experiment: evaluate Stage 3, 5, 10 and 13 versions three times each; failure analysis."""
from eval.experiments.common import save, table
from eval.failure_analysis import analyse
from eval.judge_agreement import make
from eval.run_eval import evaluate

# M03 S13
VERSIONS = ["s03", "s05", "s10_hybrid", "s13"]
# M03 S13
COLS = ["route_ok", "tools_ok", "correct", "extra_calls", "latency", "cost"]


# M03 S13
def main(repeats: int = 3):
    rows, fails = [], {}
    for v in VERSIONS:
        r = evaluate(v, repeats=repeats)
        rows.append([v, r["n_cases"]] + [f"{r['summary'][k]} ± {r['std_across_repeats'].get(k, 0)}"
                                         if r['summary'][k] is not None else "–" for k in COLS])
        fails[v] = analyse(f"results_{v}.json")
    md = f"### S13 evaluation (test set, {repeats} repeats; mean ± std across repeats)\n\n" + table(["version", "cases"] + COLS, rows)
    md += "\nNote: s03 and s05 are run only on the cases their tools allow (min_stage), so n differs.\n"
    md += "\n**Failure categories (all repeats):**\n\n" + table(
        ["version", "failed rows"] + ["misroute", "wrong tool", "bad arguments", "retrieval miss", "hallucination", "gave up"],
        [[v, f["n_failed"]] + [f["counts"].get(k, 0) for k in ["misroute", "wrong tool", "bad arguments", "retrieval miss", "hallucination", "gave up"]]
         for v, f in fails.items()])
    make("results_s13.json")          # 20 cases for YOUR hand grading -> eval/hand_grading.csv
    save("s13", {"failures": fails}, md)


if __name__ == "__main__":
    main()
