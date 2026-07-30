# scripts/newpaper_pkg/arxiv.py
"""arXiv Atom API fallback when ADS has no record yet."""
import xml.etree.ElementTree as ET

import requests

from .model import PaperMeta

_API = "http://export.arxiv.org/api/query"
_ATOM = "{http://www.w3.org/2005/Atom}"


def _to_ads_author(name: str) -> str:
    """'Jane Q. Researcher' -> 'Researcher, Jane Q.'"""
    parts = name.split()
    if len(parts) == 1:
        return parts[0]
    return f"{parts[-1]}, {' '.join(parts[:-1])}"


def fetch(arxiv_id: str) -> PaperMeta:
    r = requests.get(_API, params={"id_list": arxiv_id}, timeout=30)
    r.raise_for_status()
    entry = ET.fromstring(r.content).find(f"{_ATOM}entry")
    if entry is None:
        raise LookupError(f"arXiv has no record for {arxiv_id}")
    title = entry.findtext(f"{_ATOM}title", "").strip()
    abstract = " ".join(entry.findtext(f"{_ATOM}summary", "").split())
    published = entry.findtext(f"{_ATOM}published", "")
    year = int(published[:4])
    authors = [_to_ads_author(a.findtext(f"{_ATOM}name", "").strip())
               for a in entry.findall(f"{_ATOM}author")]
    bibtex = (
        f"@misc{{arXiv:{arxiv_id},\n"
        f"  author = {{{' and '.join(authors)}}},\n"
        f"  title = {{{title}}},\n"
        f"  year = {{{year}}},\n"
        f"  eprint = {{{arxiv_id}}},\n"
        f"  archivePrefix = {{arXiv}}\n}}"
    )
    return PaperMeta(
        title=title, authors=authors, year=year, abstract=abstract,
        bibtex=bibtex, arxiv_id=arxiv_id, esources=["EPRINT_PDF"],
        bibtex_pending=True,
    )
