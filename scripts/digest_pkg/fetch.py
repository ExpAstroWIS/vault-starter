#!/usr/bin/env python3
# scripts/digest_pkg/fetch.py
"""CLI: survey recent ADS literature across the user's standing topics.

Usage (from scripts/): python -m digest_pkg.fetch --days 7 [--rows 200]

Queries ADS once per standing topic query — vault.config.yaml's
`topic_queries` list when set, else TOPIC_QUERIES — restricted to a recent-date
window, merges/dedupes hits across topics, drops anything already present in
the vault, and prints the result as JSON to stdout.

Privacy: only the topic query strings below are sent to ADS — never vault
note contents.
"""
import argparse
import json
import sys

import requests

import personal
from newpaper_pkg import config
from newpaper_pkg.ads import _headers, _SEARCH

from . import dedupe

# Built-in fallback queries, used only when vault.config.yaml has no
# topic_queries list (see _topics below). Keep aligned with the
# research_areas list in vault.config.yaml at the vault root.
TOPIC_QUERIES: list[str] = [
    "white dwarfs",
    "double white dwarfs",
    "double white dwarf mergers",
    "type Ia supernova progenitors",
    "initial-to-final mass relation",
    "LISA galactic binaries",
    "white dwarf planetary systems debris",
    "white dwarf main sequence binaries post-common-envelope",
]

_FL = "bibcode,title,author,year,abstract,pubdate,identifier"
_DEFAULT_ROWS = 200


def _topics() -> list[str]:
    """Standing topic queries: vault.config.yaml's `topic_queries` when set
    (written by /setup in starter vaults), else the built-in list above."""
    return personal.topic_queries() or TOPIC_QUERIES


def _date_filter(days: int) -> str:
    return f"entdate:[NOW-{days}DAYS TO NOW]"


def build_query(topic: str, days: int) -> str:
    """Full ADS query string for one topic within the recent-date window."""
    return (
        f'({topic}) AND {_date_filter(days)} '
        f"AND collection:astronomy AND (bibstem:(arXiv) OR property:refereed)"
    )


def _extract_arxiv_id(doc: dict) -> str | None:
    for ident in doc.get("identifier", []) or []:
        if ident.lower().startswith("arxiv:"):
            return ident.split(":", 1)[1]
    return None


def _to_candidate(doc: dict, topic: str) -> dict:
    authors = list(doc.get("author", []))
    return {
        "bibcode": doc.get("bibcode"),
        "arxiv_id": _extract_arxiv_id(doc),
        "title": (doc.get("title") or [""])[0],
        "authors": authors[:3],
        "author_count": len(authors),
        "abstract": (doc.get("abstract") or "").strip(),
        "pubdate": doc.get("pubdate"),
        "matched_topics": [topic],
    }


def _merge(candidates: list[dict]) -> list[dict]:
    """Merge candidates across topic queries, unioning matched_topics by bibcode."""
    by_key: dict[str, dict] = {}
    order: list[str] = []
    for c in candidates:
        key = c["bibcode"] or c["arxiv_id"] or c["title"]
        if key in by_key:
            existing = by_key[key]
            for t in c["matched_topics"]:
                if t not in existing["matched_topics"]:
                    existing["matched_topics"].append(t)
        else:
            by_key[key] = c
            order.append(key)
    return [by_key[k] for k in order]


def search_topic(topic: str, days: int, rows: int) -> list[dict]:
    """Query ADS for one topic; return raw candidate dicts."""
    r = requests.get(
        _SEARCH,
        params={"q": build_query(topic, days), "fl": _FL, "rows": rows},
        headers=_headers(),
        timeout=30,
    )
    r.raise_for_status()
    docs = r.json().get("response", {}).get("docs", [])
    return [_to_candidate(d, topic) for d in docs]


def fetch_all(days: int, rows: int = _DEFAULT_ROWS) -> list[dict]:
    """Run every topic query, merge/dedupe hits, and return raw candidates
    (before vault-presence filtering)."""
    all_candidates: list[dict] = []
    for topic in _topics():
        all_candidates.extend(search_topic(topic, days, rows))
    return _merge(all_candidates)


def _vault_bibtex_texts() -> list[str]:
    return [
        p.read_text(encoding="utf-8")
        for p in (config.NOTES_DIR / "papers").glob("* - BibTeX.md")
    ]


def _vault_paper_filenames() -> list[str]:
    return [
        p.name
        for p in (config.NOTES_DIR / "papers").glob("*.md")
        if not p.name.endswith(" - BibTeX.md")
    ]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Fetch recent ADS papers across standing research topics."
    )
    ap.add_argument("--days", type=int, default=7, help="lookback window in days")
    ap.add_argument(
        "--rows", type=int, default=_DEFAULT_ROWS, help="max rows per topic query"
    )
    args = ap.parse_args(argv)

    try:
        candidates = fetch_all(args.days, args.rows)
    except requests.RequestException as e:
        print(f"ADS request failed: {e}", file=sys.stderr)
        return 1
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        return 1

    kept = dedupe.dedupe_candidates(
        candidates, _vault_bibtex_texts(), _vault_paper_filenames()
    )
    print(json.dumps(kept, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
