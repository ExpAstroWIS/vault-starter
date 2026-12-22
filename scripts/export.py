#!/usr/bin/env python3
# scripts/export.py
"""Render an export-intermediate markdown draft into a shareable format.

Usage:
  python scripts/export.py DRAFT.md --format pdf|html|pptx|beamer|marp|latex|docx|odt|email|whatsapp
                           [--outdir DIR] [--vault DIR]

The draft is the medium-adapted markdown written by the /export skill, with
Obsidian wikilinks still intact. This script flattens links (paper links ->
real citations from the paired BibTeX notes), writes the resolved markdown
next to the artifacts, and renders. Everything runs locally.
"""
from __future__ import annotations

import argparse
import datetime
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_pkg import citations, render, resolve  # noqa: E402

DEFAULT_VAULT = Path(__file__).resolve().parent.parent

STYLE_FOR = {
    "pptx": "markdown", "docx": "markdown", "odt": "markdown",
    "marp": "markdown", "email": "plain",
    "whatsapp": "plain",
    "beamer": "latex", "latex": "latex",
    "html": "markdown", "pdf": "markdown",  # HTML/PDF docs
}


def slugify(name: str) -> str:
    s = re.sub(r"[^\w\s-]", "", name.lower(), flags=re.UNICODE).strip()
    return re.sub(r"[\s_]+", "-", s)[:60] or "export"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path, help="draft markdown (wikilinks intact)")
    ap.add_argument("--format", required=True, choices=sorted(STYLE_FOR))
    ap.add_argument("--outdir", type=Path, default=None)
    ap.add_argument("--vault", type=Path, default=DEFAULT_VAULT)
    args = ap.parse_args(argv)

    md = args.input.read_text(encoding="utf-8")
    stem = args.input.stem
    outdir = args.outdir or (args.vault / "exports" /
                             f"{datetime.date.today():%Y-%m-%d}-{slugify(stem)}")
    outdir.mkdir(parents=True, exist_ok=True)

    cmap = citations.load_citation_map(args.vault / "obsidian" / "papers")
    result = resolve.flatten(md, cmap, args.vault, STYLE_FOR[args.format])

    resolved = outdir / f"{stem}.resolved.md"
    resolved.write_text(result.text, encoding="utf-8")

    bib = None
    if STYLE_FOR[args.format] == "latex" and result.used:
        bib = outdir / "refs.bib"
        citations.write_bib(result.used, bib)

    try:
        outputs = render.render(resolved, args.format, outdir, stem, bib_path=bib)
    except render.RenderError as e:
        for p in e.outputs:  # artifacts written before the failure
            print(p)
        print(f"RENDER FAILED — resolved markdown kept at {resolved}\n{e}",
              file=sys.stderr)
        return 1

    for p in [resolved, *([bib] if bib else []), *outputs]:
        print(p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
