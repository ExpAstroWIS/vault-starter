"""Citation map from the vault's paired BibTeX notes.

Each paper note `Author et al (year) - Title.md` in obsidian/papers/ is
paired with `Author et al (year) - BibTeX.md` holding the ADS BibTeX entry
in a fenced code block. This module parses those into Citation records
keyed by the shared filename prefix, e.g. "Vance et al (2018)".
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

BIBTEX_SUFFIX = " - BibTeX"

KEY_RE = re.compile(r"@\w+\{([^,\s]+)\s*,")
FIELD_RE = re.compile(r"^\s*(\w+)\s*=\s*[{\"](.+?)[}\"],?\s*$", re.MULTILINE)
PREFIX_RE = re.compile(r"^(.*)\((\d{4}[a-z]?)\)$")

JOURNAL_MACROS = {
    r"\mnras": "MNRAS", r"\apj": "ApJ", r"\apjl": "ApJL", r"\apjs": "ApJS",
    r"\aap": "A\\&A", r"\aj": "AJ", r"\pasp": "PASP", r"\pasa": "PASA",
    r"\nat": "Nature", r"\prd": "Phys. Rev. D", r"\prl": "Phys. Rev. Lett.",
    r"\araa": "ARA\\&A", r"\physrep": "Phys. Rep.", r"\apss": "Ap\\&SS",
}


@dataclass
class Citation:
    prefix: str        # filename prefix shared with the paper note, e.g. "Vance et al (2018)"
    key: str           # BibTeX key, e.g. "2018MNRAS.476.2584M"
    text: str          # display text, e.g. "Vance et al. 2018"
    url: str | None    # best link: ADS > arXiv > DOI
    bibtex: str        # the raw @ENTRY{...} block


def _display_text(prefix: str) -> str:
    m = PREFIX_RE.match(prefix.strip())
    if not m:
        return prefix
    names = m.group(1).strip().replace(" et al", " et al.")
    return f"{names} {m.group(2)}"


def _best_url(fields: dict) -> str | None:
    if fields.get("adsurl"):
        return fields["adsurl"]
    if fields.get("eprint"):
        return f"https://arxiv.org/abs/{fields['eprint']}"
    if fields.get("doi"):
        return f"https://doi.org/{fields['doi']}"
    return None


def parse_bibtex_note(path: Path) -> Citation | None:
    text = path.read_text(encoding="utf-8")
    m = re.search(r"```[^\n]*\n(@.+?)\n?```", text, re.DOTALL)
    if not m:
        return None
    entry = m.group(1).strip()
    key_m = KEY_RE.search(entry)
    if not key_m:
        return None
    fields = {k.lower(): v for k, v in FIELD_RE.findall(entry)}
    stem = path.stem
    prefix = stem[: -len(BIBTEX_SUFFIX)] if stem.endswith(BIBTEX_SUFFIX) else stem
    return Citation(
        prefix=prefix,
        key=key_m.group(1),
        text=_display_text(prefix),
        url=_best_url(fields),
        bibtex=entry,
    )


def load_citation_map(papers_dir: Path) -> dict[str, Citation]:
    """Map filename prefix -> Citation for every '* - BibTeX.md' note."""
    out: dict[str, Citation] = {}
    for path in sorted(papers_dir.glob("* - BibTeX.md")):
        cit = parse_bibtex_note(path)
        if cit:
            out[cit.prefix] = cit
    return out


def _expand_journal_macros(entry: str) -> str:
    for macro in sorted(JOURNAL_MACROS, key=len, reverse=True):
        entry = entry.replace("{" + macro + "}", "{" + JOURNAL_MACROS[macro] + "}")
    return entry


def latex_key(key: str) -> str:
    """Pandoc citeproc keys break on consecutive punctuation (ApJ bibcodes
    like 2026ApJ..1002..207A render as a literal '?'); underscores are safe."""
    return re.sub(r"[^A-Za-z0-9_]", "_", key)


def write_bib(cits: list[Citation], path: Path) -> None:
    entries = [
        _expand_journal_macros(c.bibtex).replace(c.key, latex_key(c.key), 1)
        for c in cits
    ]
    path.write_text("\n\n".join(entries) + "\n", encoding="utf-8")
