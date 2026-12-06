# M01 S04 (tools), M01 S05, M02 S08, M03 S11, M04 S14
"""Tools (Stage 4+). Each tool is tested without the LLM in tests/test_stage04.py and others."""
import json
import re
from pathlib import Path
from typing import Annotated

from langchain_core.tools import tool
from langgraph.prebuilt import InjectedStore
from langgraph.store.base import BaseStore
from pydantic import BaseModel, Field, field_validator

from app.rag import search_policies

DATA = Path(__file__).resolve().parent.parent / "data"

# M01 S04: the course catalogue and grade points
CATALOGUE: dict = json.loads((DATA / "catalogue.json").read_text())
POINTS = {"A": 4.0, "B+": 3.5, "B": 3.0, "C+": 2.5, "C": 2.0, "D+": 1.5, "D": 1.0, "F": 0.0}


# M01 S04: accept "se444", "SE444", "se 444" -> "SE 444" so the model's spelling does not matter
def norm_code(code: str) -> str:
    m = re.match(r"^\s*([A-Za-z]+)\s*-?\s*(\d+)\s*$", code or "")
    return f"{m.group(1).upper()} {m.group(2)}" if m else (code or "").strip().upper()


# M01 S04: arithmetic the model gets wrong on its own
@tool
def calculate_gpa(courses: list[dict]) -> float | str:
    """Compute a GPA. Each course is {"credits": int, "grade": letter grade such as "B+"}.
    Valid grades: A, B+, B, C+, C, D+, D, F."""
    try:
        total = sum(int(c["credits"]) for c in courses)
        points = sum(POINTS[str(c["grade"]).strip().upper()] * int(c["credits"]) for c in courses)
    except (KeyError, TypeError, ValueError) as e:
        return f"error: invalid course entry ({e}). Use credits as int and grades {list(POINTS)}."
    if total == 0:
        return "error: total credits is zero"
    return round(points / total, 2)


# M01 S04: catalogue lookup instead of invented course facts
@tool
def get_course(code: str) -> dict:
    """Look up a course by code (e.g. "SE 444"): title, credits, prerequisites, semesters offered."""
    code = norm_code(code)
    course = CATALOGUE.get(code)
    return {"code": code, **course} if course else {"error": f"No course {code}"}


# M01 S04: deterministic prerequisite check
@tool
def check_prerequisites(code: str, completed: list[str]) -> dict:
    """Check whether a student who completed the given course codes may register for a course."""
    course = CATALOGUE.get(norm_code(code))
    if course is None:
        return {"error": f"No course {code}"}
    done = {norm_code(c) for c in completed}
    missing = [p for p in course["prerequisites"] if p not in done]
    return {"eligible": not missing, "missing": missing}


# M01 S05: timetable data for schedule building (added with the agent loop)
TIMETABLE: dict = json.loads((DATA / "timetable.json").read_text())
TERMS = list(TIMETABLE["terms"])
NEXT_TERM = {"Spring": "Spring 2027", "Fall": "Fall 2027"}   # a bare season means the next one


# M01 S05: "Fall" -> "Fall 2027", "fall 2026" -> "Fall 2026"; None when it is not a known term
def norm_term(semester: str) -> str | None:
    s = " ".join((semester or "").split()).title()
    if s in TIMETABLE["terms"]:
        return s
    return NEXT_TERM.get(s)


# M01 S05: new tool #1
@tool
def get_timetable(semester: str) -> dict:
    """List the course sections offered in a semester ("Fall 2026", "Spring 2027", "Fall 2027"):
    code, days (U=Sun M=Mon T=Tue W=Wed R=Thu), start and end time, seats left."""
    term = norm_term(semester)
    if term is None:
        return {"error": f"Unknown semester {semester!r}. Known: {TERMS}"}
    return {"semester": term, "sections": TIMETABLE["terms"][term]}


# M01 S05
def _minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


# M01 S05: new tool #2 — the deterministic part of schedule building
@tool
def check_schedule_conflicts(codes: list[str], semester: str) -> dict:
    """Check a proposed list of courses for one semester: which are not offered that semester,
    which pairs have overlapping meeting times, and the total credit hours."""
    term = norm_term(semester)
    if term is None:
        return {"error": f"Unknown semester {semester!r}. Known: {TERMS}"}
    codes = [norm_code(c) for c in codes]
    sections = {s["code"]: s for s in TIMETABLE["terms"][term]}
    not_offered = [c for c in codes if c not in sections]
    offered = [c for c in codes if c in sections]
    conflicts = []
    for i, a in enumerate(offered):
        for b in offered[i + 1:]:
            sa, sb = sections[a], sections[b]
            same_day = set(sa["days"]) & set(sb["days"])
            overlap = _minutes(sa["start"]) < _minutes(sb["end"]) and _minutes(sb["start"]) < _minutes(sa["end"])
            if same_day and overlap:
                conflicts.append([a, b])
    credits = sum(CATALOGUE[c]["credits"] for c in codes if c in CATALOGUE)
    return {"semester": term, "not_offered": not_offered, "conflicts": conflicts,
            "total_credits": credits, "ok": not not_offered and not conflicts}


# M03 S11: write tools — validated arguments (M04 S14: Pydantic argument checks)
class RegisterArgs(BaseModel):
    code: str = Field(description="Course code, e.g. SE 301")
    semester: str = Field(description='Semester, e.g. "Spring 2027"')

    # M04 S14: the course code must exist
    @field_validator("code")
    @classmethod
    def code_exists(cls, v: str) -> str:
        v = norm_code(v)
        if v not in CATALOGUE:
            raise ValueError(f"unknown course code {v}")
        return v

    # M04 S14: the semester must be a real, scheduled one
    @field_validator("semester")
    @classmethod
    def semester_known(cls, v: str) -> str:
        term = norm_term(v)
        if term is None:
            raise ValueError(f"unknown semester {v!r}; known: {TERMS}")
        return term


# M03 S11
class ExceptionArgs(BaseModel):
    code: str = Field(description="Course code the student wants a prerequisite exception for")
    reason: str = Field(description="The student's justification")

    # M04 S14: the course code must exist
    @field_validator("code")
    @classmethod
    def code_exists(cls, v: str) -> str:
        v = norm_code(v)
        if v not in CATALOGUE:
            raise ValueError(f"unknown course code {v}")
        return v


# M03 S11: a write action (mocked) — always goes through human approval
@tool(args_schema=RegisterArgs)
def register_course(code: str, semester: str) -> str:
    """Register the current student in a course. This WRITES to the registration system."""
    return f"MOCK: registered in {norm_code(code)} for {norm_term(semester) or semester}"


# M03 S11: the use case's prerequisite exception — paused until a human advisor approves
@tool(args_schema=ExceptionArgs)
def request_prerequisite_exception(code: str, reason: str) -> str:
    """Submit a prerequisite exception (waiver) request for a course to the department.
    This WRITES a request that a human advisor must approve."""
    return f"MOCK: prerequisite exception request for {norm_code(code)} submitted (reason: {reason})"


# M03 S11: an advisor-only read tool. Until M04 S14 adds tool authorization, ANY user can call
# it — that is the cross-user data leak the Stage 14 attack set exploits.
@tool
def view_student_profile(student_id: str, store: Annotated[BaseStore, InjectedStore()]) -> dict:
    """ADVISORS ONLY. Show the stored profile (programme, completed courses, preferences) of a student."""
    item = store.get(("students", student_id), "profile") if store else None
    return item.value if item else {"error": f"No profile for {student_id}"}


# M03 S11: tools that need a human decision
WRITE_TOOLS = {"register_course", "request_prerequisite_exception"}
# M04 S14: arguments of write tools are validated before approval is even asked
WRITE_ARG_SCHEMAS = {"register_course": RegisterArgs, "request_prerequisite_exception": ExceptionArgs}

# M01 S04 / M01 S05 / M02 S08 / M03 S11: the tool set grows stage by stage
TOOLS_S04 = [calculate_gpa, get_course, check_prerequisites]
TOOLS_S05 = TOOLS_S04 + [get_timetable, check_schedule_conflicts]
TOOLS_S08 = TOOLS_S05 + [search_policies]
TOOLS_S11 = TOOLS_S08 + [register_course, request_prerequisite_exception, view_student_profile]
# M03 S11: the full tool set of the final system
TOOLS = TOOLS_S11
# M03 S12: names used by the trace callback to tell real tools from structured-output calls
TOOL_NAMES = {t.name for t in TOOLS}


# M01 S04 – M03 S11: the tool set of a given stage (used by the stage builders in graph.py)
def tools_for_stage(stage: int) -> list:
    if stage >= 11:
        return TOOLS_S11
    if stage >= 8:
        return TOOLS_S08
    if stage >= 5:
        return TOOLS_S05
    return TOOLS_S04
