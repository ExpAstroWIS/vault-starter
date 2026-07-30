# scripts/tests/test_maintenance_arxiv.py
import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from maintenance_pkg import arxiv_updates
from newpaper_pkg import config

ARXIV_BIBTEX = """---
title: "Gan et al (2026) - BibTeX"
tags:
  - Bibtex
created: "2026-07-15T18:12:34"
modified: "2026-07-15T18:12:34"
creator: Author
---
```
@ARTICLE{2026arXiv260710177G,
       author = {{Gan}, Tianjun},
        title = "{Stellar Multiplicity of M Dwarfs}",
      journal = {arXiv e-prints},
     keywords = {Earth and Planetary Astrophysics},
         year = 2026,
        month = jul,
          eid = {arXiv:2607.10177},
        pages = {arXiv:2607.10177},
archivePrefix = {arXiv},
       eprint = {2607.10177},
 primaryClass = {astro-ph.EP},
       adsurl = {https://ui.adsabs.harvard.edu/abs/2026arXiv260710177G},
      adsnote = {Provided by the SAO/NASA Astrophysics Data System}
}
```
"""

PUBLISHED_BIBTEX = """```
@ARTICLE{2026ApJ...111...22A,
       author = {{Someone}, A.},
        title = "{A Published Paper}",
      journal = {\\apj},
         year = 2026,
}
```
"""


def _resp(payload):
    r = MagicMock()
    r.json.return_value = payload
    r.raise_for_status = MagicMock()
    return r


# --- bibcode_from_note ---

def test_bibcode_from_note_extracts_key():
    assert arxiv_updates.bibcode_from_note(ARXIV_BIBTEX) == "2026arXiv260710177G"


def test_bibcode_from_note_none_when_absent():
    assert arxiv_updates.bibcode_from_note("no bibtex here") is None


# --- is_arxiv_bibcode ---

@pytest.mark.parametrize("bibcode", [
    "2026arXiv260710177G",
    "2026arXiv260708856A",
])
def test_is_arxiv_bibcode_positive(bibcode):
    assert arxiv_updates.is_arxiv_bibcode(bibcode) is True


@pytest.mark.parametrize("bibcode", [
    "2026ApJ...111...22A",
    "2019MNRAS.490.5888L",
])
def test_is_arxiv_bibcode_negative(bibcode):
    assert arxiv_updates.is_arxiv_bibcode(bibcode) is False


# --- is_arxiv_only ---

def test_is_arxiv_only_true_for_arxiv_key():
    assert arxiv_updates.is_arxiv_only(ARXIV_BIBTEX) is True


def test_is_arxiv_only_true_via_journal_line_even_with_odd_key():
    text = """```
@ARTICLE{2026odd_key_A,
      journal = {arXiv e-prints},
}
```
"""
    assert arxiv_updates.is_arxiv_only(text) is True


def test_is_arxiv_only_false_for_published():
    assert arxiv_updates.is_arxiv_only(PUBLISHED_BIBTEX) is False


# --- paper_note_for ---

def test_paper_note_for_found(tmp_path):
    bibtex = tmp_path / "Gan et al (2026) - BibTeX.md"
    bibtex.write_text(ARXIV_BIBTEX)
    note = tmp_path / "Gan et al (2026) - Stellar Multiplicity.md"
    note.write_text("body")
    assert arxiv_updates.paper_note_for(bibtex) == note


def test_paper_note_for_missing(tmp_path):
    bibtex = tmp_path / "Gan et al (2026) - BibTeX.md"
    bibtex.write_text(ARXIV_BIBTEX)
    assert arxiv_updates.paper_note_for(bibtex) is None


def test_paper_note_for_ambiguous(tmp_path):
    bibtex = tmp_path / "Gan et al (2026) - BibTeX.md"
    bibtex.write_text(ARXIV_BIBTEX)
    (tmp_path / "Gan et al (2026) - Title One.md").write_text("a")
    (tmp_path / "Gan et al (2026) - Title Two.md").write_text("b")
    assert arxiv_updates.paper_note_for(bibtex) is None


def test_paper_note_for_lettered_bibtex_pairs_with_letterless_paper_note(tmp_path):
    """Disambiguation letters live on the BibTeX note only (see DECISIONS.md
    2026-07-15 / .claude/memory/reference-bibtex-letter-convention.md)."""
    bibtex = tmp_path / "Author et al (2026b) - BibTeX.md"
    bibtex.write_text(ARXIV_BIBTEX)
    note = tmp_path / "Author et al (2026) - Some Title.md"
    note.write_text("body, no bibtex link needed since it's the only match\n")
    assert arxiv_updates.paper_note_for(bibtex) == note


def test_paper_note_for_same_year_collision_resolved_via_body_link(tmp_path):
    bibtex_b = tmp_path / "Author et al (2026b) - BibTeX.md"
    bibtex_b.write_text(ARXIV_BIBTEX)
    (tmp_path / "Author et al (2026a) - BibTeX.md").write_text(PUBLISHED_BIBTEX)

    note_a = tmp_path / "Author et al (2026) - First Title.md"
    note_a.write_text("see [[Author et al (2026a) - BibTeX]]\n")
    note_b = tmp_path / "Author et al (2026) - Second Title.md"
    note_b.write_text("see [[Author et al (2026b) - BibTeX|BibTeX]]\n")

    assert arxiv_updates.paper_note_for(bibtex_b) == note_b


def test_paper_note_for_same_year_collision_no_body_link_is_ambiguous(tmp_path):
    bibtex_b = tmp_path / "Author et al (2026b) - BibTeX.md"
    bibtex_b.write_text(ARXIV_BIBTEX)
    (tmp_path / "Author et al (2026) - First Title.md").write_text("no link here\n")
    (tmp_path / "Author et al (2026) - Second Title.md").write_text("no link here either\n")
    assert arxiv_updates.paper_note_for(bibtex_b) is None


# --- pdf_from_note ---

def test_pdf_from_note_plain_link_with_alias():
    text = "see [[Gan et al (2026) - Title.pdf|The paper]] for more"
    assert arxiv_updates.pdf_from_note(text) == "Gan et al (2026) - Title.pdf"


def test_pdf_from_note_embed_form():
    text = "![[Gan et al (2026) - Title.pdf]]"
    assert arxiv_updates.pdf_from_note(text) == "Gan et al (2026) - Title.pdf"


def test_pdf_from_note_colon_in_name():
    text = "[[Author (2026) - Title: subtitle.pdf|The paper]]"
    assert arxiv_updates.pdf_from_note(text) == "Author (2026) - Title: subtitle.pdf"


def test_pdf_from_note_none_when_no_pdf():
    assert arxiv_updates.pdf_from_note("no pdf links [[Some Note]]") is None


# --- count_pdf_annotations ---

def test_count_pdf_annotations_counts_highlight(tmp_path):
    fitz = pytest.importorskip("fitz")
    pdf_path = tmp_path / "a.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Hello world")
    page.add_highlight_annot(fitz.Rect(70, 70, 200, 90))
    doc.save(pdf_path)
    doc.close()
    assert arxiv_updates.count_pdf_annotations(pdf_path) == 1


def test_count_pdf_annotations_zero_for_plain_pdf(tmp_path):
    fitz = pytest.importorskip("fitz")
    pdf_path = tmp_path / "b.pdf"
    doc = fitz.open()
    doc.new_page()
    doc.save(pdf_path)
    doc.close()
    assert arxiv_updates.count_pdf_annotations(pdf_path) == 0


def test_count_pdf_annotations_missing_file(tmp_path):
    assert arxiv_updates.count_pdf_annotations(tmp_path / "nope.pdf") is None


# --- pdfpp_refs ---

def test_pdfpp_refs_counts_page_and_annotation_links(tmp_path):
    (tmp_path / "note.md").write_text(
        "![[Some Paper.pdf#page=2&rect=1,2,3,4&color=yellow|p.2]]\n"
        "[[Some Paper.pdf#page=3]]\n"
    )
    out = arxiv_updates.pdfpp_refs("Some Paper.pdf", tmp_path)
    assert len(out) == 1
    assert out[0]["page_links"] == 2
    assert out[0]["annotation_links"] == 1
    assert out[0]["note"] == "note.md"


def test_pdfpp_refs_handles_parens_and_spaces_in_name(tmp_path):
    (tmp_path / "note.md").write_text(
        "[[Author et al (2026) - Title.pdf#page=1&selection=1,2,3,4|p.1]]\n"
    )
    out = arxiv_updates.pdfpp_refs("Author et al (2026) - Title.pdf", tmp_path)
    assert len(out) == 1
    assert out[0]["annotation_links"] == 1


def test_pdfpp_refs_skips_dotdirs(tmp_path):
    hidden = tmp_path / ".obsidian"
    hidden.mkdir()
    (hidden / "note.md").write_text("[[Some Paper.pdf#page=1]]\n")
    out = arxiv_updates.pdfpp_refs("Some Paper.pdf", tmp_path)
    assert out == []


def test_pdfpp_refs_empty_when_no_refs(tmp_path):
    (tmp_path / "note.md").write_text("no refs here")
    assert arxiv_updates.pdfpp_refs("Some Paper.pdf", tmp_path) == []


# --- check_ads ---

def test_check_ads_maps_via_identifier_and_leaves_unchanged(monkeypatch):
    monkeypatch.setattr(arxiv_updates.config, "ads_token", lambda: "tok")
    payload = {"response": {"docs": [
        {"bibcode": "2026ApJ...111...22A", "identifier": ["2026arXiv260710177G", "10.3847/x"]},
        {"bibcode": "2026arXiv260708856A", "identifier": ["2026arXiv260708856A"]},
    ]}}
    calls = []

    def fake_get(url, params=None, headers=None, timeout=None):
        calls.append(params)
        return _resp(payload)

    monkeypatch.setattr(arxiv_updates.requests, "get", fake_get)
    out = arxiv_updates.check_ads(["2026arXiv260710177G", "2026arXiv260708856A"])
    assert out["2026arXiv260710177G"] == "2026ApJ...111...22A"
    assert out["2026arXiv260708856A"] == "2026arXiv260708856A"
    assert len(calls) == 1


def test_check_ads_chunks_by_20(monkeypatch):
    monkeypatch.setattr(arxiv_updates.config, "ads_token", lambda: "tok")
    calls = []

    def fake_get(url, params=None, headers=None, timeout=None):
        calls.append(params)
        return _resp({"response": {"docs": []}})

    monkeypatch.setattr(arxiv_updates.requests, "get", fake_get)
    bibcodes = [f"2026arXiv{i:09d}A" for i in range(25)]
    arxiv_updates.check_ads(bibcodes)
    assert len(calls) == 2


def test_check_ads_absent_bibcode_not_in_result(monkeypatch):
    monkeypatch.setattr(arxiv_updates.config, "ads_token", lambda: "tok")
    monkeypatch.setattr(arxiv_updates.requests, "get",
                         lambda *a, **k: _resp({"response": {"docs": []}}))
    out = arxiv_updates.check_ads(["2026arXiv260710177G"])
    assert out == {}


# --- main / CLI ---

def _make_vault(tmp_path):
    notes = tmp_path / "obsidian"
    papers_notes = notes / "papers"
    papers_notes.mkdir(parents=True)
    papers_dir = tmp_path / "papers"
    papers_dir.mkdir()

    # Paper 1: arXiv-only, will be found published on ADS
    bibtex1 = papers_notes / "Gan et al (2026) - BibTeX.md"
    bibtex1.write_text(ARXIV_BIBTEX)
    note1 = papers_notes / "Gan et al (2026) - Stellar Multiplicity.md"
    note1.write_text("[[Gan et al (2026) - Stellar Multiplicity.pdf|The paper]]\n")
    fitz = pytest.importorskip("fitz")
    pdf1 = papers_dir / "Gan et al (2026) - Stellar Multiplicity.pdf"
    doc = fitz.open()
    doc.new_page()
    doc.save(pdf1)
    doc.close()

    # Paper 2: arXiv-only, stays arXiv-only, no pdf link (missing pdf -> error)
    bibtex2_text = """```
@ARTICLE{2026arXiv260799999Z,
      journal = {arXiv e-prints},
}
```
"""
    bibtex2 = papers_notes / "Zed et al (2026) - BibTeX.md"
    bibtex2.write_text(bibtex2_text)
    note2 = papers_notes / "Zed et al (2026) - Some Title.md"
    note2.write_text("no pdf link here\n")

    return tmp_path, notes, papers_dir


def test_main_end_to_end_online(tmp_path, monkeypatch, capsys):
    vault_root, notes_dir, papers_dir = _make_vault(tmp_path)
    monkeypatch.setattr(config, "VAULT_ROOT", vault_root)
    monkeypatch.setattr(config, "NOTES_DIR", notes_dir)
    monkeypatch.setattr(config, "PAPERS_DIR", papers_dir)
    monkeypatch.setattr(arxiv_updates.config, "ads_token", lambda: "tok")

    payload = {"response": {"docs": [
        {"bibcode": "2026ApJ...111...22A", "identifier": ["2026arXiv260710177G"]},
        {"bibcode": "2026arXiv260799999Z", "identifier": ["2026arXiv260799999Z"]},
    ]}}
    monkeypatch.setattr(arxiv_updates.requests, "get", lambda *a, **k: _resp(payload))

    rc = arxiv_updates.main([])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)

    assert out["checked"] == 2
    assert out["offline"] is False
    by_bibcode = {p["bibcode"]: p for p in out["papers"]}

    p1 = by_bibcode["2026arXiv260710177G"]
    assert p1["published_bibcode"] == "2026ApJ...111...22A"
    assert p1["bibtex_note"] == "obsidian/papers/Gan et al (2026) - BibTeX.md"
    assert p1["paper_note"] == "obsidian/papers/Gan et al (2026) - Stellar Multiplicity.md"
    assert p1["pdf"] == "papers/Gan et al (2026) - Stellar Multiplicity.pdf"
    assert p1["pdf_annotations"] == 0

    p2 = by_bibcode["2026arXiv260799999Z"]
    assert p2["published_bibcode"] is None
    assert p2["pdf"] is None

    assert any("Zed et al (2026)" in e or "pdf" in e.lower() for e in out["errors"])


def test_main_offline_skips_ads(tmp_path, monkeypatch, capsys):
    vault_root, notes_dir, papers_dir = _make_vault(tmp_path)
    monkeypatch.setattr(config, "VAULT_ROOT", vault_root)
    monkeypatch.setattr(config, "NOTES_DIR", notes_dir)
    monkeypatch.setattr(config, "PAPERS_DIR", papers_dir)

    def boom(*a, **k):
        raise AssertionError("ADS should not be called in --offline mode")

    monkeypatch.setattr(arxiv_updates.requests, "get", boom)

    rc = arxiv_updates.main(["--offline"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["offline"] is True
    assert all(p["published_bibcode"] is None for p in out["papers"])


def test_main_ads_exception_degrades_gracefully(tmp_path, monkeypatch, capsys):
    vault_root, notes_dir, papers_dir = _make_vault(tmp_path)
    monkeypatch.setattr(config, "VAULT_ROOT", vault_root)
    monkeypatch.setattr(config, "NOTES_DIR", notes_dir)
    monkeypatch.setattr(config, "PAPERS_DIR", papers_dir)
    monkeypatch.setattr(arxiv_updates.config, "ads_token", lambda: "tok")

    def boom(*a, **k):
        raise RuntimeError("network down")

    monkeypatch.setattr(arxiv_updates.requests, "get", boom)

    rc = arxiv_updates.main([])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert all(p["published_bibcode"] is None for p in out["papers"])
    assert any("ADS" in e or "network" in e for e in out["errors"])


def test_main_skips_bibtex_without_key(tmp_path, monkeypatch, capsys):
    """journal = {arXiv e-prints} but no parseable @TYPE{key,} header:
    record an error, don't emit a paper record or send "None" to ADS."""
    vault_root, notes_dir, papers_dir = _make_vault(tmp_path)
    broken = notes_dir / "papers" / "Broken et al (2026) - BibTeX.md"
    broken.write_text("```\njournal = {arXiv e-prints},\n```\n")
    monkeypatch.setattr(config, "VAULT_ROOT", vault_root)
    monkeypatch.setattr(config, "NOTES_DIR", notes_dir)
    monkeypatch.setattr(config, "PAPERS_DIR", papers_dir)
    monkeypatch.setattr(arxiv_updates.config, "ads_token", lambda: "tok")

    seen = []

    def fake_get(url, params=None, **k):
        seen.append(params["q"])
        return _resp({"response": {"docs": []}})

    monkeypatch.setattr(arxiv_updates.requests, "get", fake_get)

    rc = arxiv_updates.main([])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["checked"] == 2  # the broken note is not counted
    assert all(p["bibcode"] for p in out["papers"])
    assert any("Broken et al (2026)" in e for e in out["errors"])
    assert all("None" not in q for q in seen)


# --- advance-access ("tmp") bibcodes ---

@pytest.mark.parametrize("bibcode", [
    "2026MNRAS.tmp.1264C",
    "2025MNRAS.tmp..893X",
])
def test_is_tmp_bibcode_positive(bibcode):
    assert arxiv_updates.is_tmp_bibcode(bibcode) is True


@pytest.mark.parametrize("bibcode", [
    "2026MNRAS.550g1195O",
    "2026arXiv260710177G",
    "2018ApJS..236...16V",
])
def test_is_tmp_bibcode_negative(bibcode):
    assert arxiv_updates.is_tmp_bibcode(bibcode) is False


TMP_BIBTEX = """```
@ARTICLE{2026MNRAS.tmp.1264C,
       author = {{Cutolo}, Anna-Maria},
        title = "{Some advance-access paper}",
      journal = {\\mnras},
          doi = {10.1093/mnras/stag1349},
         year = 2026,
}
```
"""


def test_main_checks_tmp_bibcode_notes(tmp_path, monkeypatch, capsys):
    """Advance-access (volume 'tmp') papers stay in the check until the final
    bibcode is assigned; a canonical bibcode that is still tmp is not an update."""
    vault_root, notes_dir, papers_dir = _make_vault(tmp_path)
    bibtex = notes_dir / "papers" / "Cutolo et al (2026) - BibTeX.md"
    bibtex.write_text(TMP_BIBTEX)
    note = notes_dir / "papers" / "Cutolo et al (2026) - Some advance-access paper.md"
    note.write_text("no pdf link here\n")
    monkeypatch.setattr(config, "VAULT_ROOT", vault_root)
    monkeypatch.setattr(config, "NOTES_DIR", notes_dir)
    monkeypatch.setattr(config, "PAPERS_DIR", papers_dir)
    monkeypatch.setattr(arxiv_updates.config, "ads_token", lambda: "tok")

    payload = {"response": {"docs": [
        {"bibcode": "2026MNRAS.tmp.1264C", "identifier": ["2026MNRAS.tmp.1264C"]},
    ]}}
    monkeypatch.setattr(arxiv_updates.requests, "get", lambda *a, **k: _resp(payload))

    rc = arxiv_updates.main([])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    by_bibcode = {p["bibcode"]: p for p in out["papers"]}
    assert "2026MNRAS.tmp.1264C" in by_bibcode          # tmp paper is checked
    assert by_bibcode["2026MNRAS.tmp.1264C"]["published_bibcode"] is None


def test_main_tmp_to_final_bibcode_is_an_update(tmp_path, monkeypatch, capsys):
    vault_root, notes_dir, papers_dir = _make_vault(tmp_path)
    bibtex = notes_dir / "papers" / "Cutolo et al (2026) - BibTeX.md"
    bibtex.write_text(TMP_BIBTEX)
    note = notes_dir / "papers" / "Cutolo et al (2026) - Some advance-access paper.md"
    note.write_text("no pdf link here\n")
    monkeypatch.setattr(config, "VAULT_ROOT", vault_root)
    monkeypatch.setattr(config, "NOTES_DIR", notes_dir)
    monkeypatch.setattr(config, "PAPERS_DIR", papers_dir)
    monkeypatch.setattr(arxiv_updates.config, "ads_token", lambda: "tok")

    payload = {"response": {"docs": [
        {"bibcode": "2026MNRAS.551.2001C", "identifier": ["2026MNRAS.tmp.1264C"]},
    ]}}
    monkeypatch.setattr(arxiv_updates.requests, "get", lambda *a, **k: _resp(payload))

    rc = arxiv_updates.main([])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    by_bibcode = {p["bibcode"]: p for p in out["papers"]}
    assert by_bibcode["2026MNRAS.tmp.1264C"]["published_bibcode"] == "2026MNRAS.551.2001C"
