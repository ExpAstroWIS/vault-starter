from pathlib import Path
from unittest.mock import patch, MagicMock
from newpaper_pkg import arxiv

FIX = Path(__file__).parent / "fixtures"


def _resp(text):
    r = MagicMock()
    r.text = text
    r.content = text.encode("utf-8")
    r.raise_for_status = MagicMock()
    return r


def test_fetch_arxiv_builds_meta():
    xml = (FIX / "arxiv_atom.xml").read_text()
    with patch("newpaper_pkg.arxiv.requests.get", return_value=_resp(xml)):
        meta = arxiv.fetch("2502.99999")
    assert meta.title == "A Very New Preprint Title"
    assert meta.authors == ["Researcher, Jane Q.", "Coauthor, John"]
    assert meta.year == 2025
    assert meta.abstract == "This is the abstract of a brand new preprint."
    assert meta.arxiv_id == "2502.99999"
    assert meta.bibtex_pending is True
    assert "@misc" in meta.bibtex.lower() or "@article" in meta.bibtex.lower()
