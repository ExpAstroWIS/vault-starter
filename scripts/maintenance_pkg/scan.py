"""Detect in-scope notes (timestamp + git union) and classify them."""
import re
import subprocess
from pathlib import Path

from newpaper_pkg import config, resolve
from enrich_pkg import parse


def note_timestamp(text: str) -> str | None:
    fm, _ = parse.split(text)
    m = re.search(r'^modified:\s*(.+)$', fm, re.MULTILINE)
    if not m:
        m = re.search(r'^created:\s*(.+)$', fm, re.MULTILINE)
    if not m:
        return None
    return parse._unquote(m.group(1))


def is_note_file(p: Path) -> bool:
    if p.suffix != ".md":
        return False
    if p.name.lower().endswith(" - bibtex.md"):
        return False
    if any(part.startswith(".") for part in p.parts):
        return False
    return True


def all_notes() -> list[Path]:
    return sorted(p for p in config.NOTES_DIR.rglob("*.md") if is_note_file(p))


def git_changed_notes() -> set[Path]:
    out = subprocess.run(
        ["git", "status", "--porcelain", "--", "obsidian"],
        cwd=config.VAULT_ROOT, capture_output=True, text=True, check=True,
    ).stdout
    changed = set()
    for line in out.splitlines():
        if not line.strip():
            continue
        path = line[3:].strip()
        # handle rename — split BEFORE stripping quotes so quoted paths with
        # spaces are not corrupted (git emits: "old name.md" -> "new name.md")
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        path = path.strip().strip('"')
        p = (config.VAULT_ROOT / path).resolve()
        if is_note_file(p) and p.exists():  # deleted notes have status but no file
            changed.add(p)
    return changed


def changed_since(last_run: str | None) -> list[Path]:
    result = set(git_changed_notes())
    if last_run is not None:
        for p in all_notes():
            ts = note_timestamp(p.read_text(encoding="utf-8"))
            if ts is not None and ts > last_run:
                result.add(p.resolve())
    return sorted(result)


_URLISH = re.compile(r'\S*(?:arxiv\.org|adsabs\.harvard\.edu|scixplorer\.org|doi\.org|arXiv:|10\.\d{4})\S*',
                     re.IGNORECASE)


def note_tags(text: str) -> list[str]:
    fm, _ = parse.split(text)
    return parse._block_list(fm, "tags")


def find_identifier(body: str) -> tuple[str, str] | None:
    candidates = _URLISH.findall(body) + body.split()
    for tok in candidates:
        tok = tok.strip().strip(".,;)('\"<>")
        try:
            return resolve.classify(tok)
        except ValueError:
            continue
    return None


def classify_note(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    fm, body = parse.split(text)
    tags = parse._block_list(fm, "tags")
    rec = {"path": str(path), "tags": tags, "identifier": None, "route": "enrich"}
    if "digest" in tags:
        ident = find_identifier(body)
        if ident:
            rec["identifier"] = f"{ident[0]}:{ident[1]}"
            rec["route"] = "newpaper"
        else:
            rec["route"] = "digest-malformed"
    elif "projectify" in tags:
        rec["route"] = "note2project"
    return rec
