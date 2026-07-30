# scripts/tests/test_enrich_concepts.py
from enrich_pkg import concepts


def test_override_expands_abbreviation():
    assert concepts.readable_name("WD", notes={}) == "White dwarf"
    assert concepts.readable_name("IFMR", notes={}) == "Initial-final mass relation"


def test_autosplit_camelcase():
    assert concepts.readable_name("CommonEnvelope", notes={}) == "Common envelope"
    assert concepts.readable_name("AtmosphericModels", notes={}) == "Atmospheric models"


def test_existing_note_match_wins_over_autosplit():
    # a note titled "Common Envelope" should be reused verbatim (case/space-insensitive)
    notes = {concepts._norm("Common Envelope"): "Common Envelope"}
    # override still wins for tags listed in OVERRIDES; use a non-override tag
    assert concepts.readable_name("StellarEvolution",
                                  notes={concepts._norm("Stellar Evolution"): "Stellar Evolution"}) \
        == "Stellar Evolution"


def _fake_notes_dir(tmp_path, monkeypatch, tags, authors=()):
    """Point config.NOTES_DIR at a tmp dir holding 3 synthetic paper notes,
    each carrying `tags` (so every tag clears min_count=3) and `authors`."""
    papers = tmp_path / "papers"
    papers.mkdir()
    tag_block = "".join(f"  - {t}\n" for t in tags)
    author_block = "".join(f'  - "{a}"\n' for a in authors)
    for i in range(3):
        body = "---\ntags:\n" + tag_block
        if author_block:
            body += "paper_authors:\n" + author_block
        body += "---\n"
        (papers / f"Paper {i} (2020) - Title.md").write_text(body, encoding="utf-8")
    monkeypatch.setattr(concepts.config, "NOTES_DIR", tmp_path)


def test_author_surnames_and_structural_excluded(tmp_path, monkeypatch):
    _fake_notes_dir(tmp_path, monkeypatch,
                    tags=["Papers", "Bibtex", "Review", "Koester", "WD"],
                    authors=["Koester, D."])
    tt = concepts.topical_tags(3)
    assert "Papers" not in tt and "Bibtex" not in tt
    assert "Review" not in tt  # EXCLUDE document type
    # an author surname must not be a topical concept
    assert "Koester" not in tt
    assert "WD" in tt  # a genuine topical tag survives


def test_eclipsing_tags_consolidate_to_one_title(tmp_path, monkeypatch):
    _fake_notes_dir(tmp_path, monkeypatch,
                    tags=["Eclipsing", "EclipsingBinaries"])
    v = concepts.vocabulary(3)
    assert v.get("Eclipsing") == "Eclipsing binaries"
    assert v.get("EclipsingBinaries") == "Eclipsing binaries"
