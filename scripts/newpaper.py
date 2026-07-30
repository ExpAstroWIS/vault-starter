#!/usr/bin/env python3
# scripts/newpaper.py
"""Create a vault paper entry (PDF + paper note + BibTeX note) from an identifier."""
import argparse
import sys
from datetime import datetime

import personal
from newpaper_pkg import arxiv as arxiv_mod
from newpaper_pkg import config, naming, notes, pdf, resolve


def main(argv=None):
    ap = argparse.ArgumentParser(description="Add a paper to the Obsidian vault.")
    ap.add_argument("identifier", help="ADS bibcode/URL, arXiv id/URL, or DOI")
    ap.add_argument("--tags", default="", help="comma-separated topic tags to add")
    ap.add_argument("--no-pdf", action="store_true", help="skip PDF acquisition")
    ap.add_argument("--overwrite", action="store_true", help="overwrite existing notes")
    args = ap.parse_args(argv)

    has_token = True
    try:
        config.ads_token()
    except RuntimeError:
        has_token = False

    if not has_token:
        # No ADS token: arXiv identifiers can still be resolved directly.
        try:
            kind, value = resolve.classify(args.identifier)
        except ValueError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 1
        if kind != "arxiv":
            print(
                "ERROR: no ADS token available. Set ADS_DEV_KEY or add it to "
                "scripts/config.local.\nBibcodes and DOIs require ADS. "
                "arXiv IDs work without a token.",
                file=sys.stderr,
            )
            return 2
        print("WARNING: no ADS token — using arXiv metadata directly.")
        try:
            meta = arxiv_mod.fetch(value)
        except LookupError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 1
    else:
        try:
            meta = resolve.to_meta(args.identifier)
        except (ValueError, LookupError) as e:
            print(f"ERROR: could not resolve {args.identifier!r}: {e}", file=sys.stderr)
            return 1

    prefix = naming.author_prefix(meta.authors)
    base_no_letter = naming.base(prefix, meta.year)
    letter = resolve.disambiguation_letter(base_no_letter)
    base = naming.base(prefix, meta.year, letter)
    # Only the BibTeX note carries the disambiguation letter; the paper note
    # and PDF are distinguished by their title text.
    stem = f"{base_no_letter} - {meta.title}"

    tags = naming.base_tags(meta.authors, special_surname=personal.author_surname())
    extra = [t.strip() for t in args.tags.split(",") if t.strip()]
    for t in extra:
        if t not in tags:
            tags.append(t)

    pdf_name = None
    if not args.no_pdf:
        pdf_name = pdf.acquire(meta, stem)
        if pdf_name is None:
            print("WARNING: no PDF filed; note will note the missing embed.")

    timestamp = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    try:
        paths = notes.write_notes(meta, stem, base, tags, pdf_name, timestamp,
                                  overwrite=args.overwrite, creator=personal.creator())
    except FileExistsError as e:
        print(f"ERROR: note already exists: {e}. Re-run with --overwrite to replace.",
              file=sys.stderr)
        return 3

    print("\nCreated:")
    print(f"  paper : {paths['paper'].name}")
    print(f"  bibtex: {paths['bibtex'].name}")
    if pdf_name:
        print(f"  pdf   : {pdf_name}")
    if meta.bibtex_pending:
        print("  note  : BibTeX is an arXiv stub (paper not yet in ADS).")
    print(f"  tags  : {', '.join(tags)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
