#!/usr/bin/env python3
# scripts/digest_pkg/citations.py
"""CLI: find new citations to the user's papers since a given date.

Usage (from scripts/):
    python -m digest_pkg.citations --since YYYY-MM-DD [--orcid <id>]

The ORCID defaults to the `orcid:` key in vault.config.yaml (see personal.py);
`--orcid` overrides it. Errors out if neither is set.

Three-step ADS flow:
    1. `orcid:<id>` query -> the user's bibcodes (first ~50).
    2. One `citations(bibcode:B1 OR bibcode:B2 ...)` query, restricted to
       `entdate:[<since> TO NOW]`, for the union of new citing papers.
    3. For each citing paper, fetch its `reference` field and intersect with
       the user's bibcode set, to attribute which of their papers it cites.

Emits JSON to stdout: a list of citing-paper dicts with `bibcode, title,
authors, pubdate, cites` (cites = list of the user's bibcodes cited).

Privacy: only bibcodes/ORCID and ADS query strings are sent to ADS — never
vault note contents.
"""
import argparse
import json
import sys

import requests

import personal
from newpaper_pkg.ads import _headers, _SEARCH

_DEFAULT_ROWS = 50

_MY_PAPERS_FL = "bibcode"
_CITERS_FL = "bibcode,title,author,pubdate"
_REFERENCE_FL = "bibcode,reference"


def my_bibcodes(orcid: str, rows: int = _DEFAULT_ROWS) -> list[str]:
    """Step 1: query ADS for the user's own bibcodes via ORCID."""
    r = requests.get(
        _SEARCH,
        params={"q": f"orcid:{orcid}", "fl": _MY_PAPERS_FL, "rows": rows},
        headers=_headers(),
        timeout=30,
    )
    r.raise_for_status()
    docs = r.json().get("response", {}).get("docs", [])
    return [d["bibcode"] for d in docs if d.get("bibcode")]


def build_citations_query(bibcodes: list[str], since: str) -> str:
    """Full ADS query string for new citing papers within the since window."""
    or_clause = " OR ".join(f"bibcode:{b}" for b in bibcodes)
    return f"citations({or_clause}) AND entdate:[{since} TO NOW]"


def fetch_citers(bibcodes: list[str], since: str, rows: int = _DEFAULT_ROWS) -> list[dict]:
    """Step 2: query ADS for new citing papers."""
    r = requests.get(
        _SEARCH,
        params={
            "q": build_citations_query(bibcodes, since),
            "fl": _CITERS_FL,
            "rows": rows,
        },
        headers=_headers(),
        timeout=30,
    )
    r.raise_for_status()
    return r.json().get("response", {}).get("docs", [])


def fetch_reference(bibcode: str) -> list[str]:
    """Step 3 helper: fetch one citing paper's reference list."""
    r = requests.get(
        _SEARCH,
        params={"q": f"bibcode:{bibcode}", "fl": _REFERENCE_FL, "rows": 1},
        headers=_headers(),
        timeout=30,
    )
    r.raise_for_status()
    docs = r.json().get("response", {}).get("docs", [])
    if not docs:
        return []
    return list(docs[0].get("reference", []) or [])


def attribute_citations(reference: list[str], my_bibcodes_set: set[str]) -> list[str]:
    """Pure: intersect a citer's reference list with the user's bibcode set.

    Preserves the order of my_bibcodes_set as given by the caller's ordered
    input by filtering the reference list against a plain set membership
    test, then returning matches in reference order.
    """
    return [b for b in reference if b in my_bibcodes_set]


def _to_result(doc: dict, cites: list[str]) -> dict:
    return {
        "bibcode": doc.get("bibcode"),
        "title": (doc.get("title") or [""])[0],
        "authors": list(doc.get("author", [])),
        "pubdate": doc.get("pubdate"),
        "cites": cites,
    }


def find_new_citations(since: str, orcid: str, rows: int = _DEFAULT_ROWS) -> list[dict]:
    """Run the full 3-step flow and return shaped results."""
    mine = my_bibcodes(orcid, rows)
    if not mine:
        return []
    mine_set = set(mine)
    citers = fetch_citers(mine, since, rows)
    results = []
    for doc in citers:
        bibcode = doc.get("bibcode")
        reference = fetch_reference(bibcode) if bibcode else []
        cites = attribute_citations(reference, mine_set)
        results.append(_to_result(doc, cites))
    return results


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Find new ADS citations to the user's papers since a date."
    )
    ap.add_argument("--since", required=True, help="lookback date, YYYY-MM-DD")
    ap.add_argument(
        "--orcid",
        default=personal.orcid(),
        help="ORCID id (default: the `orcid:` key in vault.config.yaml)",
    )
    ap.add_argument(
        "--rows", type=int, default=_DEFAULT_ROWS, help="max rows per ADS query"
    )
    args = ap.parse_args(argv)

    if not args.orcid:
        print(
            "No ORCID: pass --orcid or set `orcid:` in vault.config.yaml.",
            file=sys.stderr,
        )
        return 2

    try:
        results = find_new_citations(args.since, args.orcid, args.rows)
    except requests.RequestException as e:
        print(f"ADS request failed: {e}", file=sys.stderr)
        return 1
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        return 1

    print(json.dumps(results, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
