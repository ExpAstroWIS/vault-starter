"""Find arXiv-only papers and ask ADS for published versions (CLI: python -m maintenance_pkg.arxiv_updates)."""
import argparse
import json
import re
import sys
from pathlib import Path

import requests

from newpaper_pkg import config

_BIBCODE = re.compile(r"@[A-Za-z]+\{([^,\s]+),")
_ARXIV_BIBCODE = re.compile(r"^\d{4}arXiv[\d.]+[A-Za-z]$")
# advance-access records carry 'tmp' in the bibcode volume field
# (e.g. 2026MNRAS.tmp.1264C) until the final volume/pages are assigned
_TMP_BIBCODE = re.compile(r"^\d{4}[\w&.]+\.tmp[.\d]+[A-Za-z]$")
_JOURNAL_ARXIV = re.compile(r"journal\s*=\s*\{arXiv e-prints\}")
_WIKILINK = re.compile(r"!?\[\[([^\]]+?)\]\]")
_LETTER_SUFFIX = re.compile(r"\((\d{4})[a-z]\)$")
_SEARCH = "https://api.adsabs.harvard.edu/v1/search/query"
_CHUNK = 20


def bibcode_from_note(text: str) -> str | None:
    m = _BIBCODE.search(text)
    return m.group(1) if m else None


def is_arxiv_bibcode(bibcode: str) -> bool:
    return bool(_ARXIV_BIBCODE.match(bibcode))


def is_tmp_bibcode(bibcode: str) -> bool:
    return bool(_TMP_BIBCODE.match(bibcode))


def is_arxiv_only(text: str) -> bool:
    bibcode = bibcode_from_note(text)
    if bibcode and is_arxiv_bibcode(bibcode):
        return True
    return bool(_JOURNAL_ARXIV.search(text))


def paper_note_for(bibtex_path: Path) -> Path | None:
    """Sibling paper note for a BibTeX note.

    Disambiguation letters (e.g. `(2026b)`) live on the BibTeX note only —
    the paper note keeps the letterless `(2026)`. So same-year collisions
    are resolved via the candidate's own `[[... - BibTeX]]` body link.
    """
    bibtex_stem = bibtex_path.name[: -len(" - BibTeX.md")]
    prefix = _LETTER_SUFFIX.sub(r"(\1)", bibtex_stem)
    candidates = [
        p for p in bibtex_path.parent.glob(f"{prefix} - *.md")
        if not p.name.endswith(" - BibTeX.md")
    ]
    if len(candidates) == 1:
        return candidates[0]
    if len(candidates) < 2:
        return None

    link_re = re.compile(
        r"\[\[" + re.escape(bibtex_stem) + r" - BibTeX(?:\|[^\]]*)?\]\]"
    )
    linked = [
        p for p in candidates
        if link_re.search(p.read_text(encoding="utf-8"))
    ]
    if len(linked) != 1:
        return None
    return linked[0]


def pdf_from_note(text: str) -> str | None:
    for raw in _WIKILINK.findall(text):
        target = raw.split("|", 1)[0].split("#", 1)[0].strip()
        if target.lower().endswith(".pdf"):
            return target
    return None


def count_pdf_annotations(pdf_path: Path) -> int | None:
    import fitz
    if not pdf_path.exists():
        return None
    try:
        doc = fitz.open(pdf_path)
    except Exception:
        return None
    try:
        count = 0
        for page in doc:
            for annot in page.annots() or []:
                if annot.type[1] not in ("Link", "Popup", "Widget"):
                    count += 1
        return count
    finally:
        doc.close()


def pdfpp_refs(pdf_name: str, notes_dir: Path) -> list[dict]:
    pattern = re.compile(
        r"\[\[" + re.escape(pdf_name) + r"#(page=[^\]|]*)"
    )
    out = []
    for md in notes_dir.rglob("*.md"):
        if any(part.startswith(".") for part in md.relative_to(notes_dir).parts):
            continue
        text = md.read_text(encoding="utf-8")
        fragments = pattern.findall(text)
        if not fragments:
            continue
        annotation_links = sum(
            1 for f in fragments
            if "selection=" in f or "rect=" in f or "annotation=" in f
        )
        out.append({
            "note": md.relative_to(notes_dir).as_posix(),
            "page_links": len(fragments),
            "annotation_links": annotation_links,
        })
    return out


def check_ads(bibcodes: list[str]) -> dict[str, str]:
    out = {}
    headers = {"Authorization": f"Bearer {config.ads_token()}"}
    for i in range(0, len(bibcodes), _CHUNK):
        chunk = bibcodes[i:i + _CHUNK]
        q = "identifier:(" + " OR ".join(f'"{b}"' for b in chunk) + ")"
        r = requests.get(
            _SEARCH,
            params={"q": q, "fl": "bibcode,identifier", "rows": 2 * len(chunk)},
            headers=headers,
            timeout=30,
        )
        r.raise_for_status()
        docs = r.json().get("response", {}).get("docs", [])
        for bibcode in chunk:
            for doc in docs:
                if bibcode == doc.get("bibcode") or bibcode in doc.get("identifier", []):
                    out[bibcode] = doc["bibcode"]
                    break
    return out


def _rel(path: Path) -> str:
    return path.relative_to(config.VAULT_ROOT).as_posix()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="arxiv_updates")
    ap.add_argument("--offline", action="store_true",
                    help="skip the ADS lookup for published versions")
    args = ap.parse_args(argv)

    errors = []
    records = []
    bibcodes = []

    papers_dir = config.NOTES_DIR / "papers"
    for bibtex_path in sorted(papers_dir.glob("* - BibTeX.md")):
        text = bibtex_path.read_text(encoding="utf-8")
        bibcode = bibcode_from_note(text)
        if not (is_arxiv_only(text) or (bibcode and is_tmp_bibcode(bibcode))):
            continue
        if bibcode is None:
            errors.append(f"no bibcode key in {_rel(bibtex_path)}")
            continue
        bibcodes.append(bibcode)

        note = paper_note_for(bibtex_path)
        if note is None:
            errors.append(f"no unambiguous paper note for {_rel(bibtex_path)}")

        pdf = None
        pdf_annotations = None
        refs = []
        if note is not None:
            note_text = note.read_text(encoding="utf-8")
            pdf_name = pdf_from_note(note_text)
            if pdf_name is None:
                errors.append(f"no PDF link in {_rel(note)}")
            else:
                pdf_path = config.PAPERS_DIR / pdf_name
                pdf_annotations = count_pdf_annotations(pdf_path)
                if pdf_annotations is None:
                    errors.append(f"missing/unreadable PDF: {pdf_name}")
                    pdf = None
                else:
                    pdf = _rel(pdf_path)
                refs = pdfpp_refs(pdf_name, config.NOTES_DIR)
                notes_prefix = config.NOTES_DIR.relative_to(config.VAULT_ROOT)
                for ref in refs:
                    ref["note"] = (notes_prefix / ref["note"]).as_posix()

        records.append({
            "bibcode": bibcode,
            "bibtex_note": _rel(bibtex_path),
            "paper_note": _rel(note) if note is not None else None,
            "pdf": pdf,
            "pdf_annotations": pdf_annotations,
            "pdfpp_refs": refs,
            "published_bibcode": None,
        })

    published = {}
    offline = args.offline
    if not offline and bibcodes:
        try:
            published = check_ads(bibcodes)
        except Exception as exc:
            errors.append(f"ADS request failed: {exc}")

    for rec in records:
        canon = published.get(rec["bibcode"])
        if canon and canon != rec["bibcode"] and not is_arxiv_bibcode(canon):
            rec["published_bibcode"] = canon

    print(json.dumps(
        {"checked": len(records), "offline": offline, "papers": records, "errors": errors},
        indent=2, ensure_ascii=False,
    ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
