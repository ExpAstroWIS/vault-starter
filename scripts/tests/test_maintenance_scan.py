# scripts/tests/test_maintenance_scan.py
from maintenance_pkg import scan


def test_note_timestamp_prefers_modified():
    text = '---\ntitle: X\ncreated: "2026-01-01T00:00:00"\nmodified: "2026-06-29T09:00:00"\n---\nbody'
    assert scan.note_timestamp(text) == "2026-06-29T09:00:00"


def test_note_timestamp_falls_back_to_created():
    text = '---\ntitle: X\ncreated: "2026-01-01T00:00:00"\n---\nbody'
    assert scan.note_timestamp(text) == "2026-01-01T00:00:00"


def test_note_timestamp_none_when_absent():
    assert scan.note_timestamp("---\ntitle: X\n---\nbody") is None


def test_is_note_file_excludes_bibtex_and_nonmd(tmp_path):
    assert scan.is_note_file(tmp_path / "Doe et al (2020) - Title.md")
    assert not scan.is_note_file(tmp_path / "Doe et al (2020) - BibTeX.md")
    assert not scan.is_note_file(tmp_path / "Papers.base")


def test_git_changed_notes_quoted_rename(tmp_path, monkeypatch):
    """Rename of a note with spaces in its name must return the NEW path, quotes stripped."""
    import subprocess
    from unittest.mock import MagicMock

    obsidian_dir = tmp_path / "obsidian"
    obsidian_dir.mkdir()
    # Simulate the actual new file existing so is_note_file can resolve it
    new_note = obsidian_dir / "New Note With Spaces.md"
    new_note.write_text("---\ntitle: New\n---\n")

    # git status --porcelain emits quoted paths for renames containing spaces
    porcelain_line = 'R  "obsidian/Old Note With Spaces.md" -> "obsidian/New Note With Spaces.md"'
    mock_result = MagicMock()
    mock_result.stdout = porcelain_line + "\n"

    monkeypatch.setattr(scan.config, "VAULT_ROOT", tmp_path)
    monkeypatch.setattr(scan.config, "NOTES_DIR", obsidian_dir)
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: mock_result)

    changed = scan.git_changed_notes()
    assert len(changed) == 1
    result_path = next(iter(changed))
    assert result_path.name == "New Note With Spaces.md"


def test_changed_since_string_compares(tmp_path, monkeypatch):
    # two notes; one newer than baseline, one older
    newer = '---\nmodified: "2026-06-29T10:00:00"\n---\nx'
    older = '---\nmodified: "2026-05-01T10:00:00"\n---\nx'
    (tmp_path / "newer.md").write_text(newer)
    (tmp_path / "older.md").write_text(older)
    monkeypatch.setattr(scan.config, "NOTES_DIR", tmp_path)
    monkeypatch.setattr(scan, "git_changed_notes", lambda: set())
    out = scan.changed_since("2026-06-01T00:00:00")
    names = {p.name for p in out}
    assert names == {"newer.md"}


def test_find_identifier_arxiv_url():
    body = "Looks relevant.\nhttps://arxiv.org/abs/2401.12345\n"
    assert scan.find_identifier(body) == ("arxiv", "2401.12345")


def test_find_identifier_none():
    assert scan.find_identifier("just prose, no paper here") is None


def test_classify_digest_with_identifier(tmp_path):
    p = tmp_path / "Digest scratch.md"
    p.write_text('---\ntags:\n  - digest\n---\nhttps://arxiv.org/abs/2401.12345')
    r = scan.classify_note(p)
    assert r["route"] == "newpaper"
    assert r["identifier"] == "arxiv:2401.12345"


def test_classify_digest_without_identifier(tmp_path):
    p = tmp_path / "Digest scratch.md"
    p.write_text('---\ntags:\n  - digest\n---\nno link yet')
    assert scan.classify_note(p)["route"] == "digest-malformed"


def test_classify_projectify(tmp_path):
    p = tmp_path / "startrak todo.md"
    p.write_text('---\ntags:\n  - projectify\n  - startrak\n---\n- do thing')
    assert scan.classify_note(p)["route"] == "note2project"


def test_classify_plain_note_enriches(tmp_path):
    p = tmp_path / "Some note.md"
    p.write_text('---\ntags:\n  - idea\n---\nbody')
    assert scan.classify_note(p)["route"] == "enrich"
