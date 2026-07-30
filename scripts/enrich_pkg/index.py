# scripts/enrich_pkg/index.py
"""Build the global paper-note index and See-also candidate shortlists."""
import json
from pathlib import Path

from . import parse, candidates
from newpaper_pkg import config

PAPERS_NOTES_DIR = config.NOTES_DIR / "papers"
STRUCTURAL = {"Papers", "Bibtex", "AstroCoffee", "Review", "UsefulStuff"}


def note_files() -> list[Path]:
    # Exclude BibTeX companion notes. The filename suffix varies in case
    # ("- BibTeX", "- Bibtex", "- BibTex"), so match case-insensitively.
    return sorted(p for p in PAPERS_NOTES_DIR.glob("*.md")
                  if not p.name.lower().endswith(" - bibtex.md"))


def build() -> list[dict]:
    recs = []
    for p in note_files():
        text = p.read_text(encoding="utf-8")
        f = parse.fields(text)
        # Belt-and-suspenders: skip any stray BibTeX note (tag-only, no body).
        if f["tags"] == ["Bibtex"]:
            continue
        recs.append({
            "file": str(p.relative_to(config.VAULT_ROOT)),
            "stem": p.stem,
            "title": f["title"],
            "paper_year": f["paper_year"],
            "authors": f["authors"],
            "tags": f["tags"],
            "abstract": f["abstract"],
            "has_pdf": "![[" in text and ".pdf]]" in text,
            "has_summary": parse.has_summary(text),
        })
    for r in recs:
        r["candidates"] = candidates.shortlist(r, recs, STRUCTURAL, limit=25)
    return recs


def vocabulary(recs: list[dict]) -> dict:
    """tag -> count across the index (for prompts and the tag report)."""
    counts: dict[str, int] = {}
    for r in recs:
        for t in r["tags"]:
            counts[t] = counts.get(t, 0) + 1
    return dict(sorted(counts.items(), key=lambda x: (-x[1], x[0])))


def write(out_path: Path) -> dict:
    recs = build()
    payload = {"notes": recs, "vocabulary": vocabulary(recs)}
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    out = config.VAULT_ROOT / "docs/superpowers/specs/.paper-index.json"
    p = write(out)
    n = len(p["notes"])
    no_pdf = sum(1 for r in p["notes"] if not r["has_pdf"])
    print(f"indexed {n} notes ({no_pdf} without a PDF embed); "
          f"{len(p['vocabulary'])} distinct tags -> {out}")
