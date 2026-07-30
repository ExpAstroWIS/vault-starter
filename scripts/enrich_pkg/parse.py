# scripts/enrich_pkg/parse.py
"""Parse an Obsidian paper note: split frontmatter/body and extract fields.

Stdlib-only (no pyyaml), matching scripts/newpaper_pkg. Handles only the
frontmatter shapes these notes use: scalar values and block lists (tags,
paper_authors). Values may be bare or YAML double-quoted.
"""
import re

# Closing fence may be followed by a newline + body, or sit at end-of-file
# (frontmatter-only notes saved without a trailing newline).
_FM = re.compile(r"^---\n(.*?)\n---[ \t]*(?:\n(.*))?$", re.DOTALL)


def split(text: str):
    """Return (frontmatter_text, body_text). If no frontmatter, fm is ''."""
    m = _FM.match(text)
    if not m:
        return "", text
    return m.group(1), m.group(2) or ""


def _unquote(s: str) -> str:
    s = s.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1].replace('\\"', '"').replace('\\\\', '\\')
    return s


def _block_list(fm: str, key: str) -> list[str]:
    """Extract a YAML block list under `key:` (lines like '  - value')."""
    out = []
    in_block = False
    for line in fm.splitlines():
        if re.match(rf"^{re.escape(key)}:\s*$", line):
            in_block = True
            continue
        if in_block:
            m = re.match(r"^\s+-\s+(.*)$", line)
            if m:
                out.append(_unquote(m.group(1)))
            elif line.strip() == "" or line.startswith(" "):
                continue
            else:
                break
    return out


def _scalar(fm: str, key: str) -> str | None:
    m = re.search(rf"^{re.escape(key)}:\s*(.+)$", fm, re.MULTILINE)
    return _unquote(m.group(1)) if m else None


def fields(text: str) -> dict:
    fm, body = split(text)
    year = _scalar(fm, "paper_year")
    abstract = ""
    am = re.search(r"^#\s+Abstract\s*\n(.*)$", body, re.DOTALL | re.MULTILINE)
    if am:
        abstract = am.group(1).strip()
    return {
        "title": _scalar(fm, "title"),
        "paper_year": int(year) if year and year.isdigit() else None,
        "authors": _block_list(fm, "paper_authors"),
        "tags": _block_list(fm, "tags"),
        "abstract": abstract,
    }


def has_summary(text: str) -> bool:
    return bool(re.search(r"^>\s*\[![A-Za-z]+\]\+?\s+AI-generated summary\s*$",
                          text, re.MULTILINE))
