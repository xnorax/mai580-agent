"""Run the experiments of one or more milestones (M01 S01 – M04 S16).

    python -m eval.experiments.run_all M1 M2      # or: s01 s05 ...
Stage 16 cycles are interactive: python -m improve.run_cycle (then s16_cycles builds the table).
"""
import importlib
import sys

# M01 S01 – M04 S16: experiment module per stage
STAGES = {
    "M1": ["s01_baseline", "s02_workflow", "s03_routing", "s04_tools", "s05_loop"],
    "M2": ["s06_memory", "s07_long_term", "s08_rag", "s09_planning", "s10_architectures"],
    "M3": ["s11_approvals", "s12_monitoring", "s13_evaluation"],
    "M4": ["s14_security", "s15_reflection", "s16_cycles"],
}

if __name__ == "__main__":
    wanted = sys.argv[1:] or list(STAGES)
    mods = [m for w in wanted for m in (STAGES.get(w) or [x for s in STAGES.values() for x in s if x.startswith(w)])]
    for m in mods:
        print(f"\n===== {m} =====")
        importlib.import_module(f"eval.experiments.{m}").main()
