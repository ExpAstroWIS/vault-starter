from newpaper_pkg import pdf


def test_ezproxy_simple_host():
    url = "https://www.nature.com/articles/s41586-026-10624-2"
    assert pdf.ezproxy_url(url) == \
        "https://www-nature-com.ezproxy.example.edu/articles/s41586-026-10624-2"

def test_ezproxy_hyphenated_host():
    # a hyphen in the host doubles
    url = "https://iop-science.org/x"
    assert pdf.ezproxy_url(url) == \
        "https://iop--science-org.ezproxy.example.edu/x"

def test_ezproxy_preserves_query():
    url = "https://example.com/a?b=c&d=e"
    assert pdf.ezproxy_url(url) == \
        "https://example-com.ezproxy.example.edu/a?b=c&d=e"


from pathlib import Path
from unittest.mock import patch, MagicMock
from newpaper_pkg.model import PaperMeta


def test_link_gateway():
    assert pdf.link_gateway("2024X", "PUB_PDF") == \
        "https://ui.adsabs.harvard.edu/link_gateway/2024X/PUB_PDF"


def test_is_pdf_response_by_content_type():
    r = MagicMock(); r.headers = {"Content-Type": "application/pdf"}; r.content = b"%PDF-1.5"
    assert pdf.is_pdf_response(r) is True

def test_is_pdf_response_html_paywall():
    r = MagicMock(); r.headers = {"Content-Type": "text/html"}; r.content = b"<html>"
    assert pdf.is_pdf_response(r) is False

def test_newest_pdf(tmp_path):
    import os
    old = tmp_path / "old.pdf"; old.write_bytes(b"%PDF")
    os.utime(old, (1000, 1000))
    new = tmp_path / "new.pdf"; new.write_bytes(b"%PDF")
    os.utime(new, (2000, 2000))
    assert pdf.newest_pdf(tmp_path, since=1500).name == "new.pdf"
    assert pdf.newest_pdf(tmp_path, since=3000) is None


def _meta(**kw):
    base = dict(title="T", authors=["Doe, J."], year=2024, abstract="a",
                bibtex="@x", bibcode="2024X", esources=["EPRINT_PDF"], arxiv_id="2302.02611")
    base.update(kw); return PaperMeta(**base)

def test_acquire_arxiv_path(tmp_path):
    m = _meta(esources=["EPRINT_PDF"])
    pdf_bytes = b"%PDF-1.4 arxiv"
    r = MagicMock(); r.headers = {"Content-Type": "application/pdf"}; r.content = pdf_bytes
    r.raise_for_status = MagicMock()
    with patch("newpaper_pkg.pdf.config.PAPERS_DIR", tmp_path), \
         patch("newpaper_pkg.pdf.requests.get", return_value=r):
        name = pdf.acquire(m, "Doe (2024) - T")
    assert name == "Doe (2024) - T.pdf"
    assert (tmp_path / name).read_bytes() == pdf_bytes

def test_acquire_nothing_available(tmp_path):
    m = _meta(esources=[], arxiv_id=None, bibcode="2024X")
    with patch("newpaper_pkg.pdf.config.PAPERS_DIR", tmp_path):
        assert pdf.acquire(m, "Doe (2024) - T") is None
