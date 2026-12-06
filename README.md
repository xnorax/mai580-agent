# mai580-agent

Starter repository for the MAI 580 course project. You grow this one project through 16 stages.
The full instructions are in the tutorial: open `tutorial/index.html` in your browser.

## Layout

```
mai580-agent/
├── app/
│   ├── llm.py         # the model, created once
│   ├── state.py       # ONE state class that grows stage by stage
│   ├── nodes.py       # node functions
│   ├── graph.py       # build_graph(): all the wiring lives here (you write it)
│   ├── tools.py       # tools (Stage 4+)
│   ├── rag.py         # retrieval (Stage 8+)
│   ├── planning.py    # planner and executor (Stage 9+)
│   ├── monitor.py     # tracing and run logs (Stage 12+)
│   ├── guards.py      # security guards (Stage 14+)
│   └── reflection.py  # output evaluator and retry (Stage 15+)
├── data/              # catalogue.json, policies/, your use-case data
├── eval/              # test set, attack set, results (Stage 13+)
├── improve/           # improvement proposals and log.jsonl (Stage 16)
├── notes/             # progress notes and experiment tables, one note per milestone
├── tests/             # pytest, one file per stage (test_stage01.py, ...)
├── tutorial/          # index.html: the stage-by-stage tutorial
├── run.py             # command-line chat loop
├── .env.example       # copy to .env and add your key
└── requirements.txt
```

## Start

Create a Python environment with **one** of the two options below.

**Option A: conda** (Anaconda or Miniconda)

```bash
conda create -n mai580 python=3.11 -y   # create the environment once
conda activate mai580                   # run this every time you open a new terminal
pip install -r requirements.txt
```

**Option B: venv** (built into Python 3.10 or newer)

```bash
python3 -m venv .venv
source .venv/bin/activate               # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Then:

```bash
cp .env.example .env        # then add your OPENAI_API_KEY
pytest                      # fails until you write build_graph() in app/graph.py
python run.py
```

After each stage: `git tag stage-NN && git push --tags`.

## Use case A: Intelligent Academic Advisor — where each stage lives

Every piece of code is tagged with a comment `# MXX SYY` (milestone, stage). Data is synthetic (`data/README.md`).

| Stage | Main code | Test | Experiment |
|---|---|---|---|
| M01 S01 single node | `build_single_node_graph`, `call_model` | `test_stage01` | `s01_baseline` |
| M01 S02 workflow | `build_sequential_graph`, `analyze/generate/review` | `test_stage02` | `s02_workflow` |
| M01 S03 routing | `classify`, `route_by_intent`, `build_routed_graph(3)` | `test_stage03` | `s03_routing` |
| M01 S04 tools | `app/tools.py`, `make_agent`, `build_routed_graph(4)` | `test_stage04` | `s04_tools` |
| M01 S05 ReAct loop | `build_react_graph`, `invoke_with_budget`, timetable tools | `test_stage05` | `s05_loop` |
| M02 S06 short-term memory | checkpointer, `recent_messages`, SQLite in `run.py` | `test_stage06` | `s06_memory` |
| M02 S07 long-term memory | `Context`, `load_profile`, `remember`, `/forget` | `test_stage07` | `s07_long_term` |
| M02 S08 RAG | `app/rag.py`, `retrieve`, `grounded_answer`, `search_policies` | `test_stage08` | `s08_rag` |
| M02 S09 planning | `app/planning.py` | `test_stage09` | `s09_planning` |
| M02 S10 hybrid | `build_graph(version=...)`, `classify_complexity`, workflow/planner subgraphs | `test_stage10` | `s10_architectures` |
| M03 S11 human oversight | write tools, `approval` + `interrupt()`, approvals in `run.py` | `test_stage11` | `s11_approvals` |
| M03 S12 monitoring | `app/monitor.py`, `eval/summary.py` | `test_stage12` | `s12_monitoring` |
| M03 S13 evaluation | `eval/testset.jsonl`, `eval/run_eval.py`, `eval/failure_analysis.py` | `test_stage13` | `s13_evaluation` |
| M04 S14 security | `app/guards.py`, `eval/attacks.jsonl`, `eval/attacks.py` | `test_stage14` | `s14_security` |
| M04 S15 reflection | `app/reflection.py` | `test_stage15` | `s15_reflection` |
| M04 S16 self-improvement | `config/`, `app/config.py`, `improve/graph.py`, `improve/run_cycle.py` | `test_stage16` | `s16_cycles` |

```bash
conda activate mai580
pytest -m "not llm"                              # offline checks (no API key needed)
pytest                                           # everything (needs a valid OPENAI_API_KEY)
python run.py                                    # chat (SQLite memory, approvals, tracing)
python -m eval.experiments.run_all M1 M2 M3 M4   # experiments -> eval/results/sNN.md
python -m improve.run_cycle                      # one Stage 16 improvement cycle (you approve)
python -m eval.summary                           # trace summary
```

Notes per milestone: `notes/M1.md … M4.md`; diagrams: `notes/diagrams.md`.
