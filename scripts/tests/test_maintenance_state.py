# scripts/tests/test_maintenance_state.py
import json
from maintenance_pkg import state


def test_load_missing_returns_none(tmp_path, monkeypatch):
    monkeypatch.setattr(state, "STATE_PATH", tmp_path / "maintenance-state.json")
    assert state.load_last_run() is None


def test_save_then_load_roundtrips(tmp_path, monkeypatch):
    p = tmp_path / "sub" / "maintenance-state.json"
    monkeypatch.setattr(state, "STATE_PATH", p)
    state.save_last_run("2026-06-29T12:00:00")
    assert state.load_last_run() == "2026-06-29T12:00:00"
    assert json.loads(p.read_text())["last_run"] == "2026-06-29T12:00:00"


def test_load_malformed_returns_none(tmp_path, monkeypatch):
    p = tmp_path / "maintenance-state.json"
    p.write_text("not json{")
    monkeypatch.setattr(state, "STATE_PATH", p)
    assert state.load_last_run() is None
