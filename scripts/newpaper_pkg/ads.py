# scripts/newpaper_pkg/ads.py
"""SciX (formerly NASA ADS) API: search metadata + bibtex export -> PaperMeta."""
import requests

from . import config
from .model import PaperMeta

_SEARCH = "https://api.scixplorer.org/v1/search/query"
_EXPORT = "https://api.scixplorer.org/v1/export/bibtex"
_FL = "bibcode,title,author,year,abstract,doi,esources"


def _headers() -> dict:
    return {"Authorization": f"Bearer {config.ads_token()}"}


def fetch(query: str) -> PaperMeta:
    """Run an ADS search query (e.g. 'bibcode:...'), return PaperMeta with bibtex."""
    r = requests.get(
        _SEARCH,
        params={"q": query, "fl": _FL, "rows": 1},
        headers=_headers(),
        timeout=30,
    )
    r.raise_for_status()
    docs = r.json().get("response", {}).get("docs", [])
    if not docs:
        raise LookupError(f"ADS found no record for query: {query}")
    d = docs[0]
    bibcode = d["bibcode"]
    bibtex = export_bibtex(bibcode)
    return PaperMeta(
        title=d.get("title", [""])[0],
        authors=list(d.get("author", [])),
        year=int(d.get("year")),
        abstract=d.get("abstract", "").strip(),
        bibtex=bibtex,
        bibcode=bibcode,
        doi=(d.get("doi") or [None])[0],
        esources=list(d.get("esources", [])),
    )


def export_bibtex(bibcode: str) -> str:
    r = requests.post(
        _EXPORT, json={"bibcode": [bibcode]}, headers=_headers(), timeout=30
    )
    r.raise_for_status()
    return r.json()["export"].strip()
