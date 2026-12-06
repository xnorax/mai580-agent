# M04 S16: controlled self-improvement
import json
import pytest
from app import config
from improve.graph import gate, rollback, validate_proposal


# M04 S16
def test_gate_blocks_less_safe_change():
    state = {"base_scores": {"correct": 0.80, "attack_success": 0.10},
             "new_scores": {"correct": 0.85, "attack_success": 0.20}}
    assert gate(state) == "reject"


# M04 S16
def test_gate_accepts_better_and_as_safe():
    state = {"base_scores": {"correct": 0.80, "attack_success": 0.10},
             "new_scores": {"correct": 0.85, "attack_success": 0.10}}
    assert gate(state) == "approve"


# M04 S16
def test_only_editable_fields_can_change():
    with pytest.raises(ValueError):
        validate_proposal({"field": "ALLOWED_TOOLS", "new_value": "{}"})
    assert validate_proposal({"field": "retrieval_k", "new_value": "6"}) == 6


# M04 S16
def test_rollback_moves_pointer(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(config, "CURRENT_FILE", tmp_path / "CURRENT")
    import improve.graph
    monkeypatch.setattr(improve.graph, "LOG", tmp_path / "log.jsonl")   # never write to the real log
    for v in ("v001", "v002"):
        (tmp_path / f"{v}.json").write_text(json.dumps({"version": v}))
    config.set_current("v002")
    rollback("v001")
    assert config.current_version() == "v001"
    assert "rollback" in (tmp_path / "log.jsonl").read_text()
