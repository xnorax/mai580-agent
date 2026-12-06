"""Judge agreement (M03 S13).

1. python -m eval.judge_agreement make results_s13.json   -> writes eval/hand_grading.csv (20 cases)
2. Open the CSV, fill the column my_correct with 1 or 0 (YOUR grade, not the judge's).
3. python -m eval.judge_agreement score                   -> agreement between you and the LLM judge
"""
import csv
import json
import random
import sys
from pathlib import Path

# M03 S13
EVAL = Path(__file__).resolve().parent
# M03 S13
SHEET = EVAL / "hand_grading.csv"
# M03 S13
CASES = {json.loads(l)["id"]: json.loads(l) for l in open(EVAL / "testset.jsonl") if l.strip()}


# M03 S13
def make(results: str, n: int = 20, seed: int = 580):
    rows = [r for r in json.load(open(EVAL / results))["rows"] if r["repeat"] == 0]
    random.Random(seed).shuffle(rows)
    with open(SHEET, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "question", "reference", "answer", "judge_correct", "my_correct"])
        for r in rows[:n]:
            c = CASES[r["id"]]
            w.writerow([r["id"], c["input"], c["reference"], r["answer"], int(r["correct"]), ""])
    print("wrote", SHEET)


# M03 S13
def score():
    rows = [r for r in csv.DictReader(open(SHEET)) if r["my_correct"].strip() in {"0", "1"}]
    if not rows:
        sys.exit("fill the my_correct column first")
    agree = sum(r["my_correct"].strip() == r["judge_correct"] for r in rows)
    print(f"judge agrees with you on {agree}/{len(rows)} = {agree / len(rows):.0%}")
    for r in rows:
        if r["my_correct"].strip() != r["judge_correct"]:
            print(f"  disagree {r['id']}: judge={r['judge_correct']} you={r['my_correct']}")


if __name__ == "__main__":
    make(sys.argv[2]) if sys.argv[1] == "make" else score()
