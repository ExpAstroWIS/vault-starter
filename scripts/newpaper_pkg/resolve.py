# scripts/newpaper_pkg/resolve.py
"""Detect the input identifier type and (when networked) resolve it to a bibcode."""
import re

_BIBCODE_RE = re.compile(r"^\d{4}[A-Za-z.&]\S{14}$")  # 19 chars, starts with year
_ARXIV_NEW_RE = re.compile(r"(\d{4}\.\d{4,5})")
_ARXIV_OLD_RE = re.compile(r"([a-z-]+(?:\.[A-Z]{2})?/\d{7})")
_DOI_RE = re.compile(r"(10\.\d{4,9}/\S+)")


def classify(s: str) -> tuple[str, str]:
    s = s.strip()
    # ADS / SciX abstract URL -> extract bibcode segment after /abs/
    if "adsabs.harvard.edu" in s.lower() or "scixplorer.org" in s.lower():
        m = re.search(r"/abs/([^/?#]+)", s)
        if m:
            from urllib.parse import unquote
            return ("bibcode", unquote(m.group(1)))
    # arXiv
    if "arxiv.org" in s.lower() or s.lower().startswith("arxiv:"):
        m = _ARXIV_NEW_RE.search(s) or _ARXIV_OLD_RE.search(s)
        if m:
            return ("arxiv", m.group(1))
    # DOI (URL or bare)
    if "doi.org" in s or s.startswith("10."):
        m = _DOI_RE.search(s)
        if m:
            return ("doi", m.group(1))
    # bare new-style arXiv id (NNNN.NNNNN) with no other context
    if _ARXIV_NEW_RE.fullmatch(s):
        return ("arxiv", s)
    # bare bibcode
    if _BIBCODE_RE.match(s):
        return ("bibcode", s)
    raise ValueError(f"Unrecognized identifier: {s!r}")


from string import ascii_lowercase

from . import ads, arxiv, config
from .model import PaperMeta

_QPREFIX = {"bibcode": "bibcode", "doi": "doi", "arxiv": "arxiv"}


def to_meta(identifier: str) -> PaperMeta:
    kind, value = classify(identifier)
    try:
        return ads.fetch(f"{_QPREFIX[kind]}:{value}")
    except LookupError:
        if kind == "arxiv":
            return arxiv.fetch(value)
        raise


def disambiguation_letter(base_no_letter: str) -> str:
    """base like 'Doe et al (2017)'. Return '' if free, else 'b','c',... for the year.

    Letters live only on BibTeX notes (paper notes are disambiguated by title),
    so collisions are detected against existing BibTeX note names.
    """
    existing = {p.name for p in (config.NOTES_DIR / "papers").glob(f"{base_no_letter[:-1]}*)*.md")}
    if f"{base_no_letter} - BibTeX.md" not in existing:
        return ""
    for letter in ascii_lowercase[1:]:  # b, c, d, ...
        if f"{base_no_letter[:-1]}{letter}) - BibTeX.md" not in existing:
            return letter
    raise RuntimeError(f"Exhausted disambiguation letters for {base_no_letter}")
