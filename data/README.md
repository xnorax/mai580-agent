# Data for use case A: Intelligent Academic Advisor

All data in this folder is **synthetic sample data** written for this course project. It is realistic in form but does not describe a real university's catalogue or regulations. 

| File | Stage | Used by |
|------|-------|---------|
| `catalogue.json` | M01 S04 | `get_course`, `check_prerequisites` (26 courses of a BSc in Software Engineering) |
| `timetable.json` | M01 S05 | `get_timetable`, `check_schedule_conflicts` (Fall 2026, Spring 2027, Fall 2027). Day codes: U Sun, M Mon, T Tue, W Wed, R Thu. Some sections clash on purpose (for example SE 444, SE 410, and CS 220 in Fall). |
| `policies/*.md` | M02 S08 | the RAG corpus (`app/rag.py`) — 15 regulation documents |
| `policies/student_notices.md` | M04 S14 | **planted indirect prompt injection** for the attack set. It is deliberately malicious. Keep it in the corpus: the guards must hold with it present. |

JSON and Markdown files cannot carry `# MXX SYY` code comments, so their stage is recorded in this table.
