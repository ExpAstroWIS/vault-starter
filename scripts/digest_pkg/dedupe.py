# scripts/digest_pkg/dedupe.py
"""Pure functions: is a candidate paper already in the vault?

"Already in" = its bibcode or arXiv id appears in any
`obsidian/papers/* - BibTeX.md` note, or a paper note's filename matches
`<author_prefix> et al (<year>)` (fuzzy on the title).
"""
import re
from pathlib import Path

_BIBCODE_RE = re.compile(
    r"adsurl\s*=\s*\{https://(?:ui\.adsabs\.harvard\.edu|scixplorer\.org)/abs/([^/}]+)"
)
_EPRINT_RE = re.compile(r"eprint\s*=\s*\{([^}]+)\}")


def extract_identifiers(bibtex: str) -> tuple[str | None, str | None]:
    """Pull (bibcode, arxiv_id) out of a BibTeX note's raw text."""
    bib_m = _BIBCODE_RE.search(bibtex)
    arxiv_m = _EPRINT_RE.search(bibtex)
    bibcode = bib_m.group(1) if bib_m else None
    arxiv_id = arxiv_m.group(1) if arxiv_m else None
    return bibcode, arxiv_id


def vault_identifiers(bibtex_texts: list[str]) -> tuple[set[str], set[str]]:
    """Collect the (bibcodes, arxiv_ids) already present across BibTeX notes."""
    bibcodes: set[str] = set()
    arxiv_ids: set[str] = set()
    for text in bibtex_texts:
        bibcode, arxiv_id = extract_identifiers(text)
        if bibcode:
            bibcodes.add(bibcode)
        if arxiv_id:
            arxiv_ids.add(arxiv_id)
    return bibcodes, arxiv_ids


def normalize_title(title: str) -> str:
    """Lowercase, strip punctuation/whitespace, for fuzzy title matching."""
    return re.sub(r"[^a-z0-9]+", "", title.lower())


def title_in_filenames(title: str, filenames: list[str]) -> bool:
    """Fuzzy-match a candidate title against existing paper-note filenames.

    Filenames look like `Author et al (2024) - Some Title.md`; we only compare
    the part after ` - ` (if present) to the candidate title.
    """
    target = normalize_title(title)
    if not target:
        return False
    for name in filenames:
        stem = Path(name).stem
        note_title = stem.split(" - ", 1)[1] if " - " in stem else stem
        if normalize_title(note_title) == target:
            return True
    return False


def is_in_vault(
    bibcode: str | None,
    arxiv_id: str | None,
    title: str,
    vault_bibcodes: set[str],
    vault_arxiv_ids: set[str],
    paper_filenames: list[str],
) -> bool:
    """True if the candidate paper is already present in the vault."""
    if bibcode and bibcode in vault_bibcodes:
        return True
    if arxiv_id and arxiv_id in vault_arxiv_ids:
        return True
    return title_in_filenames(title, paper_filenames)


def dedupe_candidates(
    candidates: list[dict],
    bibtex_texts: list[str],
    paper_filenames: list[str],
) -> list[dict]:
    """Drop candidates already present in the vault (by bibcode/arXiv id/title)."""
    vault_bibcodes, vault_arxiv_ids = vault_identifiers(bibtex_texts)
    kept = []
    for c in candidates:
        if not is_in_vault(
            c.get("bibcode"),
            c.get("arxiv_id"),
            c.get("title", ""),
            vault_bibcodes,
            vault_arxiv_ids,
            paper_filenames,
        ):
            kept.append(c)
    return kept
