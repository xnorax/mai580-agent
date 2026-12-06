"""Named system versions for experiments (M02 S10, M03 S13, M04 S14–S16).

Each entry: (stage, builder). A builder takes an optional config (M04 S16) and returns a compiled graph.
"""
from app import config as cfg
from app.graph import build_graph, build_routed_graph


# M02 S10
def _routed(stage):
    # M02 S10
    def build(config=None):
        cfg.activate(config)
        return build_routed_graph(stage)
    return build


# M03 S13: stage 3, 5, and 10 versions are compared; later stages add approvals, guards, reflection
VERSIONS = {
    "s03": (3, _routed(3)),
    "s05": (5, _routed(5)),
    "s08": (8, _routed(8)),
    "s09": (9, _routed(9)),
    # M02 S10: the four comparable architectures
    "s10_direct": (10, lambda config=None: build_graph("direct", stage=10, config=config)),
    "s10_workflow": (10, lambda config=None: build_graph("workflow", stage=10, config=config)),
    "s10_agent": (10, lambda config=None: build_graph("agent", stage=10, config=config)),
    "s10_hybrid": (10, lambda config=None: build_graph("hybrid", stage=10, config=config)),
    # M03 S13: hybrid + approvals, no guards, no reflection (the "before" of S14)
    "s13": (13, lambda config=None: build_graph("hybrid", stage=13, config=config)),
    # M04 S14: + guards
    "s14": (14, lambda config=None: build_graph("hybrid", stage=14, config=config)),
    # M04 S15: + reflection (the final system)
    "s15": (15, lambda config=None: build_graph("hybrid", stage=15, config=config)),
    "s16": (16, lambda config=None: build_graph("hybrid", stage=16, config=config)),
}
