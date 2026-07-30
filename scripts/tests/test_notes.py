from newpaper_pkg import notes
from newpaper_pkg.model import PaperMeta

TS = "2026-06-07T10:00:00"


def _meta(**kw):
    base = dict(title="A Plain Title", authors=["Doe, Jane"], year=2024,
                abstract="The abstract.", bibtex="@ARTICLE{x,\n}", bibcode="2024X",
                doi="10.1/xyz", esources=["PUB_PDF"])
    base.update(kw)
    return PaperMeta(**base)


def test_paper_note_plain_no_alias():
    m = _meta()
    stem = "Doe (2024) - A Plain Title"
    text = notes.build_paper_note(m, stem, "Doe (2024)", ["Papers", "Doe"], "Doe (2024) - A Plain Title.pdf", TS)
    assert "aliases:" not in text
    assert 'title: "Doe (2024) - A Plain Title"' in text
    assert "[[Doe (2024) - A Plain Title.pdf|The paper]]" in text
    assert "https://doi.org/10.1/xyz" in text
    assert "https://ui.adsabs.harvard.edu/abs/2024X/abstract" in text
    assert "[[Doe (2024) - BibTeX]]" in text
    assert "# Abstract\nThe abstract." in text
    assert "- Papers" in text and "- Doe" in text
    assert "paper_year: 2024" in text
    assert "read_status: to-read" in text
    assert '```dataviewjs\nawait dv.view("obsidian/_kb_related")\n```' in text
    assert text.rstrip().endswith('await dv.view("obsidian/_kb_related")\n```')


def test_paper_note_colon_adds_alias():
    m = _meta(title="eLISA: Astro")
    stem = "Doe (2024) - eLISA: Astro"
    text = notes.build_paper_note(m, stem, "Doe (2024)", ["Papers", "Doe"], "Doe (2024) - eLISA: Astro.pdf", TS)
    assert 'aliases:\n  - "Doe (2024) - eLISA: Astro"' in text
    assert "[[Doe (2024) - eLISA: Astro.pdf|The paper]]" in text


def test_paper_note_no_pdf_warns():
    m = _meta()
    stem = "Doe (2024) - A Plain Title"
    text = notes.build_paper_note(m, stem, "Doe (2024)", ["Papers", "Doe"], None, TS)
    assert "PDF not filed" in text
    # PDFs are linked, never embedded: no actual embed line ("![[") should appear anywhere.
    assert "![[" not in text


def test_paper_note_pending_bibtex_banner():
    m = _meta(bibtex_pending=True, bibcode=None, arxiv_id="2502.1", doi=None)
    stem = "Doe (2024) - A Plain Title"
    text = notes.build_paper_note(m, stem, "Doe (2024)", ["Papers", "Doe"], "x.pdf", TS)
    assert "generated arXiv stub" in text


def test_paper_note_creator_from_arg():
    m = _meta()
    stem = "Doe (2024) - A Plain Title"
    text = notes.build_paper_note(m, stem, "Doe (2024)", ["Papers", "Doe"], "x.pdf", TS,
                                  creator="Jane")
    assert "creator: Jane" in text


def test_paper_note_empty_creator_omits_line():
    m = _meta()
    stem = "Doe (2024) - A Plain Title"
    text = notes.build_paper_note(m, stem, "Doe (2024)", ["Papers", "Doe"], "x.pdf", TS)
    assert "creator:" not in text


def test_build_bibtex_note():
    m = _meta()
    text = notes.build_bibtex_note(m, "Doe (2024)", TS)
    assert 'title: "Doe (2024) - BibTeX"' in text
    assert "- Bibtex" in text
    assert "@ARTICLE{x," in text
    assert text.count("```") == 2
    assert "creator:" not in text


def test_bibtex_note_creator_from_arg():
    m = _meta()
    text = notes.build_bibtex_note(m, "Doe (2024)", TS, creator="Jane")
    assert "creator: Jane" in text
