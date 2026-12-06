"""Versioned configuration (M04 S16).

Every value the improvement loop may change lives in config/vNNN.json. The other stages
read their prompts and parameters through get(), so build_graph(config) can run any version.
"""
import json
from pathlib import Path

# M04 S16: one folder of versioned configs, and a pointer to the deployed version
ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"
CURRENT_FILE = CONFIG_DIR / "CURRENT"

# M04 S16: the ONLY fields an automated proposal may change. Tool code, allowlists and
# guard rules are not here, so they change only by a human editing code.
EDITABLE = {"agent_prompt", "router_descriptions", "complexity_descriptions",
            "retrieval_k", "chunk_size", "max_retries"}

_active: dict = {}


# M04 S16: read one version from disk
def load(version: str) -> dict:
    return json.loads((CONFIG_DIR / f"{version}.json").read_text())


# M04 S16: the deployed version (rollback() moves this pointer)
def current_version() -> str:
    return CURRENT_FILE.read_text().strip() if CURRENT_FILE.exists() else "v001"


# M04 S16
def set_current(version: str) -> None:
    load(version)                     # fail early if the version does not exist
    CURRENT_FILE.write_text(version + "\n")


# M04 S16: choose the config the nodes read. None = deployed version; str = a version; dict = as given.
# Note: process-wide. Build one graph version at a time (the eval harness does).
def activate(config: str | dict | None = None) -> dict:
    global _active
    if config is None:
        config = current_version()
    _active = load(config) if isinstance(config, str) else dict(config)
    return _active


# M04 S16: every node reads its prompt/parameter through get()
def get(key: str):
    if not _active:
        activate()
    return _active[key]
