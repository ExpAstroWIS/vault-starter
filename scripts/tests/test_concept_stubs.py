import personal
from enrich_pkg import make_concept_stubs as mcs


def _cfg(tmp_path, monkeypatch, text):
    cfg = tmp_path / "vault.config.yaml"
    cfg.write_text(text, encoding="utf-8")
    monkeypatch.setattr(personal, "CONFIG_PATH", cfg)


def test_frontmatter_creator_from_config(tmp_path, monkeypatch):
    _cfg(tmp_path, monkeypatch, 'creator: "Jane"\n')
    fm = mcs._frontmatter("Test concept", [])
    assert "creator: Jane" in fm.splitlines()


def test_frontmatter_creator_omitted_when_unset(tmp_path, monkeypatch):
    monkeypatch.setattr(personal, "CONFIG_PATH", tmp_path / "nope.yaml")
    fm = mcs._frontmatter("Test concept", [])
    assert not any(line.startswith("creator") for line in fm.splitlines())
