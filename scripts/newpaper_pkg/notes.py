# scripts/newpaper_pkg/notes.py
"""Build paper + BibTeX note text (pure) and write them to disk."""
from pathlib import Path

from . import config, naming
from .model import PaperMeta


def _q(s: str) -> str:
    """YAML double-quoted scalar."""
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'


def build_paper_note(meta: PaperMeta, stem: str, base: str, tags: list[str],
                     pdf_filename: str | None, timestamp: str,
                     creator: str = "") -> str:
    lines = ["---", f"title: {_q(stem)}"]
    if naming.needs_alias(stem):
        lines += ["aliases:", f"  - {_q(stem)}"]
    lines.append("tags:")
    lines += [f"  - {t}" for t in tags]
    lines += [
        f'created: {_q(timestamp)}',
        f'modified: {_q(timestamp)}',
    ]
    if creator:
        lines.append(f"creator: {creator}")
    lines += [
        "read_status: to-read",
        f"paper_title: {_q(meta.title)}",
        "paper_authors:",
    ]
    lines += [f"  - {_q(a)}" for a in meta.authors]
    lines += [f"paper_year: {meta.year}", "---"]

    body = []
    if pdf_filename:
        body.append(f"[[{pdf_filename}|The paper]]")
    else:
        body.append("> [!warning] PDF not filed — add the `[[<pdf filename>|The paper]]` link "
                    "manually once the PDF is in papers/.")
    body.append("")
    if meta.publisher_url:
        body += [meta.publisher_url, ""]
    if meta.ads_url:
        body += [meta.ads_url, ""]
    body += [f"[[{base} - BibTeX]]", ""]
    if meta.bibtex_pending:
        body += ["> [!note] BibTeX is a generated arXiv stub; refresh from ADS once indexed.", ""]
    body += ["# Abstract", meta.abstract, ""]
    body += ["```dataviewjs", 'await dv.view("obsidian/_kb_related")', "```"]
    return "\n".join(lines) + "\n" + "\n".join(body) + "\n"


def build_bibtex_note(meta: PaperMeta, base: str, timestamp: str,
                      creator: str = "") -> str:
    fm = [
        "---",
        f'title: {_q(base + " - BibTeX")}',
        "tags:",
        "  - Bibtex",
        f'created: {_q(timestamp)}',
        f'modified: {_q(timestamp)}',
    ]
    if creator:
        fm.append(f"creator: {creator}")
    fm.append("---")
    return "\n".join(fm) + "\n```\n" + meta.bibtex.strip() + "\n```\n"


def write_notes(meta: PaperMeta, stem: str, base: str, tags: list[str],
                pdf_filename: str | None, timestamp: str, overwrite: bool = False,
                creator: str = "") -> dict:
    """Write both notes to the papers/ notes dir. Returns paths. Raises FileExistsError unless overwrite."""
    notes_dir = config.NOTES_DIR / "papers"
    notes_dir.mkdir(parents=True, exist_ok=True)
    paper_path = notes_dir / naming.note_filename(stem)
    bibtex_path = notes_dir / naming.note_filename(f"{base} - BibTeX")
    if not overwrite:
        for p in (paper_path, bibtex_path):
            if p.exists():
                raise FileExistsError(p)
    paper_path.write_text(build_paper_note(meta, stem, base, tags, pdf_filename, timestamp,
                                           creator=creator), encoding="utf-8")
    bibtex_path.write_text(build_bibtex_note(meta, base, timestamp, creator=creator),
                           encoding="utf-8")
    return {"paper": paper_path, "bibtex": bibtex_path}
