"""Flatten Obsidian wikilinks in an export-intermediate markdown draft.

The /export skill writes a medium-adapted draft with wikilinks intact;
this module makes it self-contained for the outside world. Paper-note
links become real citations (via the BibTeX-note citation map), other
links flatten to their display text, image embeds resolve to real paths,
and PDF/note embeds become parenthetical mentions.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote

from .citations import Citation, latex_key

EMBED_RE = re.compile(r"!\[\[([^\]|]+?)(?:\|([^\]]+))?\]\]")
LINK_RE = re.compile(r"(?<!!)\[\[([^\]|]+?)(?:\|([^\]]+))?\]\]")
PAPER_PREFIX_RE = re.compile(r"^(.+?\(\d{4}[a-z]?\))(\s*-.*)?$")
BIBTEX_LINK_RE = re.compile(r"\[\[([^\]|]+?) - BibTeX\]\]")

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".bmp"}


@dataclass
class Resolved:
    text: str
    used: list[Citation] = field(default_factory=list)


def _find_image(name: str, vault_root: Path) -> Path | None:
    direct = vault_root / "images" / name
    if direct.exists():
        return direct
    hits = [p for p in vault_root.glob(f"**/{name}")
            if ".obsidian" not in p.parts]
    return hits[0] if hits else None


def flatten(md: str, citation_map: dict[str, Citation],
            vault_root: Path, style: str) -> Resolved:
    if style not in ("markdown", "plain", "latex"):
        raise ValueError(f"unknown style: {style}")
    used: dict[str, Citation] = {}

    def _citation_for(target: str) -> Citation | None:
        target = target.strip()
        m = PAPER_PREFIX_RE.match(target)
        if not m:
            return None
        # A full note name resolves via the note's own BibTeX wikilink: paper
        # notes carry no disambiguation letter, so for same-author/year papers
        # the prefix alone would hit the wrong (or no) BibTeX entry.
        if m.group(2):
            note = vault_root / "obsidian" / "papers" / f"{target}.md"
            if note.exists():
                bm = BIBTEX_LINK_RE.search(note.read_text(encoding="utf-8"))
                if bm:
                    cit = citation_map.get(bm.group(1).strip())
                    if cit:
                        return cit
        return citation_map.get(m.group(1).strip())

    def sub_embed(m: re.Match) -> str:
        name = m.group(1).strip()
        ext = Path(name).suffix.lower()
        if ext in IMAGE_EXTS:
            img = _find_image(name, vault_root)
            return (f"![]({quote(img.as_posix(), safe='/:')})"
                    if img else f"*(missing image: {name})*")
        if ext == ".pdf":
            return f"*(see {name})*"
        return f"*(see note: {name})*"

    def sub_link(m: re.Match) -> str:
        target = m.group(1).strip()
        display = (m.group(2) or "").strip()
        cit = _citation_for(target)
        if cit:
            used[cit.key] = cit
            if style == "latex":
                return f"[@{latex_key(cit.key)}]"
            if cit.url and style == "markdown":
                return f"[{cit.text}]({cit.url})"
            if cit.url and style == "plain":
                return f"{cit.text} ({cit.url})"
            return cit.text
        return display or target

    text = EMBED_RE.sub(sub_embed, md)
    text = LINK_RE.sub(sub_link, text)
    return Resolved(text=text, used=list(used.values()))
