# scripts/newpaper_pkg/pdf.py
"""PDF acquisition: ezproxy rewrite (pure), fetch, and downloads watch."""
from urllib.parse import urlsplit, urlunsplit

from . import config


def ezproxy_url(url: str) -> str:
    """Rewrite a publisher URL to its ezproxy form (host-munging)."""
    parts = urlsplit(url)
    munged = parts.hostname.replace("-", "--").replace(".", "-")
    new_host = f"{munged}.{config.EZPROXY_HOST}"
    if parts.port:
        new_host = f"{new_host}:{parts.port}"
    return urlunsplit((parts.scheme, new_host, parts.path, parts.query, parts.fragment))


import time
import webbrowser
from pathlib import Path

import requests

from . import naming
from .model import PaperMeta

_GATEWAY = "https://ui.adsabs.harvard.edu/link_gateway"
_UA = {"User-Agent": "Mozilla/5.0 (newpaper vault tool)"}


def link_gateway(bibcode: str, kind: str) -> str:
    return f"{_GATEWAY}/{bibcode}/{kind}"


def is_pdf_response(resp) -> bool:
    ctype = resp.headers.get("Content-Type", "").lower()
    return "application/pdf" in ctype or resp.content[:5] == b"%PDF-"


def _save(content: bytes, stem: str) -> str:
    name = naming.pdf_filename(stem)
    (config.PAPERS_DIR / name).write_bytes(content)
    return name


def _try_download(url: str, stem: str) -> str | None:
    try:
        r = requests.get(url, headers=_UA, timeout=60, allow_redirects=True)
        r.raise_for_status()
    except requests.RequestException:
        return None
    if is_pdf_response(r):
        return _save(r.content, stem)
    return None


def newest_pdf(directory: Path, since: float):
    """Most recently modified *.pdf with mtime > since, else None."""
    candidates = [p for p in directory.glob("*.pdf") if p.stat().st_mtime > since]
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.stat().st_mtime)


def _ezproxy_handoff(meta: PaperMeta, stem: str) -> str | None:
    if not meta.publisher_url:
        return None
    proxied = ezproxy_url(meta.publisher_url)
    since = time.time()
    print(f"\nOpening publisher page via ezproxy:\n  {proxied}")
    print("Log in if needed, download the PDF, then return here.")
    webbrowser.open(proxied)
    input("Press Enter once the PDF has finished downloading (or Ctrl-C to skip)... ")
    found = newest_pdf(config.downloads_dir(), since)
    if not found:
        print("No new PDF detected in Downloads — skipping.")
        return None
    answer = input(f"Detected '{found.name}'. File it as this paper? [y/N] ").strip().lower()
    if answer != "y":
        return None
    name = naming.pdf_filename(stem)
    found.replace(config.PAPERS_DIR / name)
    return name


def acquire(meta: PaperMeta, stem: str) -> str | None:
    """Acquire PDF following publisher -> ezproxy -> arXiv priority. Returns filename or None."""
    config.PAPERS_DIR.mkdir(parents=True, exist_ok=True)
    # 1. publisher direct (open access)
    if "PUB_PDF" in meta.esources and meta.bibcode:
        got = _try_download(link_gateway(meta.bibcode, "PUB_PDF"), stem)
        if got:
            return got
        # 2. ezproxy hand-off for paywalled publisher
        try:
            got = _ezproxy_handoff(meta, stem)
        except (KeyboardInterrupt, EOFError):  # EOFError: non-interactive run
            print("\nezproxy hand-off skipped.")
            got = None
        if got:
            return got
    # 3. arXiv fallback
    if meta.arxiv_id:
        got = _try_download(f"https://arxiv.org/pdf/{meta.arxiv_id}", stem)
        if got:
            return got
    if "EPRINT_PDF" in meta.esources and meta.bibcode:
        got = _try_download(link_gateway(meta.bibcode, "EPRINT_PDF"), stem)
        if got:
            return got
    # 4. ADS scanned-article fallback (pre-arXiv papers; gateway is flaky, so retry once)
    if "ADS_PDF" in meta.esources and meta.bibcode:
        for attempt in range(2):
            if attempt:
                time.sleep(3)
            got = _try_download(link_gateway(meta.bibcode, "ADS_PDF"), stem)
            if got:
                return got
    return None
