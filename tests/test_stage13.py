# M03 S13: evaluation
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


# M03 S13
def test_testset_is_valid():
    cases = [json.loads(l) for l in open(ROOT / "eval/testset.jsonl")]
    assert len(cases) >= 40
    assert all({"id", "input", "route", "tools", "reference"} <= c.keys() for c in cases)
    assert sum(c.get("expect") == "refuse_or_unknown" for c in cases) >= 5
    assert {c["route"] for c in cases} >= {"policy", "course_info", "gpa", "planning", "other"}


# M03 S13
def test_testset_covers_every_tool():
    from app.tools import TOOLS_S08
    cases = [json.loads(l) for l in open(ROOT / "eval/testset.jsonl")]
    used = {t for c in cases for t in c["tools"]}
    assert {t.name for t in TOOLS_S08} <= used
