# scripts/enrich_pkg/relink.py
"""Re-enrich pass: add inline wikilinks to the EXISTING AI-summary callouts of
already-summarized paper notes, WITHOUT rewriting prose or re-reading PDFs.

Mechanism: a per-note agent receives only the existing callout text plus the
linkable vocabulary (concept titles + candidate papers), and returns the SAME
callout with extra `[[...]]` markup added. Safety: we accept the result only if
stripping all wikilink markup reproduces the original text verbatim (so no
words/numbers/structure changed), then strip any link whose target is not a
legitimate destination, then splice the block back in.

Build pilot/full bundles (reads the paper index for per-note candidates):
    cd scripts && python3 -m enrich_pkg.relink bundles [--pilot N] [--out DIR]
Apply returned records (JSONL: {file, callout}):
    cd scripts && python3 -m enrich_pkg.relink apply <records.jsonl>
"""
import json
import re
import sys
from pathlib import Path

from . import parse, links, concepts, linkcase
from newpaper_pkg import config

INDEX = config.VAULT_ROOT / "docs/superpowers/specs/.paper-index.json"
PILOT_DIR = Path("/tmp/relink_pilot")
FULL_DIR = Path("/tmp/relink_full")

_HEAD = re.compile(r"^>\s*\[![A-Za-z]+\]\+?\s+AI-generated summary\s*$")
_LINK = re.compile(r"\[\[([^\]]+?)\]\]")


def extract_callout(text: str):
    """Return the AI-summary callout substring (contiguous '>' lines), or None."""
    lines = text.splitlines()
    head = next((i for i, ln in enumerate(lines) if _HEAD.match(ln)), None)
    if head is None:
        return None
    j = head
    while j < len(lines) and lines[j].startswith(">"):
        j += 1
    return "\n".join(lines[head:j])


def strip_links(s: str) -> str:
    """Unwrap every [[A|B]]->B and [[A]]->A (display text), leaving prose."""
    def repl(m):
        inner = m.group(1)
        if "|" in inner:
            return inner.split("|", 1)[1].strip()
        return inner.split("#", 1)[0].strip()
    return _LINK.sub(repl, s)


def only_links_changed(original: str, new: str) -> bool:
    """True iff `new` differs from `original` ONLY by wikilink markup."""
    return strip_links(original).strip() == strip_links(new).strip()


def _strip_with_spans(text: str):
    """Return (stripped_text, [(start, end, target), ...]) where each span marks,
    in stripped-text coordinates, the display range of a wikilink."""
    parts, spans, pos, last = [], [], 0, 0
    for m in _LINK.finditer(text):
        lit = text[last:m.start()]
        parts.append(lit); pos += len(lit)
        inner = m.group(1)
        target = inner.split("|", 1)[0].split("#", 1)[0].strip()
        display = inner.split("|", 1)[1].strip() if "|" in inner else inner.split("#", 1)[0].strip()
        start = pos
        parts.append(display); pos += len(display)
        spans.append((start, pos, target))
        last = m.end()
    parts.append(text[last:])
    return "".join(parts), spans


def transplant_links(orig: str, new: str):
    """Apply the links the agent chose in `new` onto `orig`, forcing each link's
    DISPLAY to be the original substring (byte-identical visible text). Returns
    the rebuilt callout, or None if `new` changed anything beyond case/markup or
    dropped a pre-existing link."""
    s_orig = strip_links(orig)
    s_new, spans = _strip_with_spans(new)
    if s_orig.lower() != s_new.lower():       # genuine word/space/LaTeX change
        return None
    if len(spans) < len(_LINK.findall(orig)):  # agent dropped a pre-existing link
        return None
    out, last = [], 0
    for start, end, target in spans:
        if start < last:                       # overlapping links: bail
            return None
        out.append(s_orig[last:start])
        disp = s_orig[start:end]
        out.append(f"[[{target}]]" if disp == target else f"[[{target}|{disp}]]")
        last = end
    out.append(s_orig[last:])
    return "".join(out)


def apply_one(path: Path, new_callout: str, valid: set) -> str:
    text = path.read_text(encoding="utf-8")
    orig = extract_callout(text)
    if orig is None:
        return "no-callout"
    if orig not in text:                       # defensive (line-ending mismatch)
        return "callout-not-substring"
    # Transplant the agent's chosen links onto the ORIGINAL text: visible text is
    # forced byte-identical, so any genuine prose/LaTeX edit is rejected while
    # case mistakes in the agent's display are discarded.
    transplanted = transplant_links(orig, new_callout)
    if transplanted is None:
        return "rejected-text-changed"
    cleaned, _ = links.clean_links(transplanted, valid)
    cleaned, _ = linkcase.fix_text(cleaned)    # lowercase common nouns mid-sentence
    if cleaned == orig:
        return "no-change"
    path.write_text(text.replace(orig, cleaned, 1), encoding="utf-8")
    return "changed"


# ----------------------------- bundle building ------------------------------

def _enriched_notes() -> list[dict]:
    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    return [r for r in idx["notes"] if r.get("has_summary")]


def _concept_pool() -> list[str]:
    return sorted(concepts.readable_titles(3))


def build_bundles(out_dir: Path, limit: int | None = None) -> int:
    pool = _concept_pool()
    notes = _enriched_notes()
    if limit:
        # spread the pilot across the list rather than the first N
        step = max(1, len(notes) // limit)
        notes = notes[::step][:limit]
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.json"):
        old.unlink()
    n = 0
    for i, r in enumerate(notes, 1):
        text = (config.VAULT_ROOT / r["file"]).read_text(encoding="utf-8")
        callout = extract_callout(text)
        if not callout:
            continue
        (out_dir / f"{i:04d}.json").write_text(json.dumps({
            "file": r["file"],
            "callout": callout,
            "concept_notes": pool,
            "candidates": r.get("candidates", []),
        }, ensure_ascii=False), encoding="utf-8")
        n += 1
    return n


def apply_records(jsonl: Path) -> dict:
    valid = links.valid_targets()
    counts = {}
    for line in jsonl.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        rec = json.loads(line)
        status = apply_one(config.VAULT_ROOT / rec["file"], rec["callout"], valid)
        counts[status] = counts.get(status, 0) + 1
    return counts


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "bundles":
        pilot = "--pilot" in sys.argv
        n_arg = int(sys.argv[sys.argv.index("--pilot") + 1]) if pilot else None
        out = PILOT_DIR if pilot else FULL_DIR
        if "--out" in sys.argv:
            out = Path(sys.argv[sys.argv.index("--out") + 1])
        n = build_bundles(out, n_arg)
        print(f"wrote {n} relink bundles -> {out}")
    elif cmd == "apply":
        res = apply_records(Path(sys.argv[2]))
        print("apply:", res)
    else:
        print(__doc__)
