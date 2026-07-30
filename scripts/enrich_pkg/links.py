# scripts/enrich_pkg/links.py
"""Validate inline [[wikilinks]] in enrichment text; strip any whose target is
not a legitimate link destination (safety net against hallucinated links).

A target is legitimate if it is a real note stem, an alias declared in some
note's frontmatter, OR a readable title in the concept vocabulary (the latter
lets summaries link concepts whose note does not exist YET — a dangling link
that goes live once the concept note is created)."""
import re

from . import concepts
from newpaper_pkg import config

_LINK = re.compile(r"\[\[([^\]]+?)\]\]")
# text fields that may contain inline links (NOT see_also titles, which are
# validated separately as candidates)
_TEXT_FIELDS = ("tl_dr", "key_result", "key_numbers", "method", "caveats", "relevance")


def all_titles() -> set:
    """Set of every note stem in the vault (papers + root + journal)."""
    return {p.stem for p in config.NOTES_DIR.rglob("*.md")}


def _aliases() -> set:
    """Every alias declared in any note's frontmatter."""
    out = set()
    from . import parse
    for p in config.NOTES_DIR.rglob("*.md"):
        fm, _ = parse.split(p.read_text(encoding="utf-8"))
        if fm:
            out.update(parse._block_list(fm, "aliases"))
    return out


def valid_targets() -> set:
    """The full link-allow set: note stems + aliases + concept vocabulary."""
    return all_titles() | _aliases() | concepts.readable_titles(3)


def _target(inner: str) -> str:
    return inner.split("|", 1)[0].split("#", 1)[0].strip()


def _display(inner: str) -> str:
    if "|" in inner:
        return inner.split("|", 1)[1].strip()
    return inner.split("#", 1)[0].strip()


def clean_links(text, valid: set):
    """Return (cleaned_text, n_stripped). Links whose target is not in `valid`
    are unwrapped to their display text (alias if present, else the title)."""
    if not text:
        return text, 0
    count = [0]

    def repl(m):
        inner = m.group(1)
        if _target(inner) in valid:
            return m.group(0)
        count[0] += 1
        return _display(inner)

    return _LINK.sub(repl, text), count[0]


def clean_record(rec: dict, valid: set) -> int:
    """Clean inline links in all text fields + see_also 'why' (in place).
    Returns total number of links stripped."""
    total = 0
    for f in _TEXT_FIELDS:
        if rec.get(f):
            rec[f], n = clean_links(rec[f], valid)
            total += n
    for s in rec.get("see_also", []):
        if s.get("why"):
            s["why"], n = clean_links(s["why"], valid)
            total += n
    return total
