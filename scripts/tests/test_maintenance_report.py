# scripts/tests/test_maintenance_report.py
from pathlib import Path
from maintenance_pkg import report, scan, checks, state


def test_build_report_incremental(tmp_path, monkeypatch):
    note = tmp_path / "Some note.md"
    note.write_text('---\ntitle: X\nmodified: "2026-06-29T10:00:00"\ntags:\n  - idea\n---\nbody [[Concept]]')
    monkeypatch.setattr(scan.config, "NOTES_DIR", tmp_path)
    monkeypatch.setattr(checks.config, "NOTES_DIR", tmp_path)
    monkeypatch.setattr(scan, "git_changed_notes", lambda: set())
    monkeypatch.setattr(state, "load_last_run", lambda: "2026-06-01T00:00:00")
    monkeypatch.setattr(checks, "legitimate_targets", lambda: set())
    rep = report.build_report(full=False)
    assert rep["mode"] == "incremental"
    assert any(r["route"] == "enrich" for r in rep["in_scope"])
    # Concept link is not legitimate here -> flagged broken
    assert any(f["kind"] == "broken-link" for f in rep["consistency"])


def test_build_report_full_uses_all_notes(tmp_path, monkeypatch):
    (tmp_path / "A.md").write_text('---\ntitle: A\n---\nx')
    monkeypatch.setattr(scan.config, "NOTES_DIR", tmp_path)
    monkeypatch.setattr(checks.config, "NOTES_DIR", tmp_path)
    monkeypatch.setattr(checks, "legitimate_targets", lambda: set())
    rep = report.build_report(full=True)
    assert rep["mode"] == "full"
    assert len(rep["in_scope"]) == 1
