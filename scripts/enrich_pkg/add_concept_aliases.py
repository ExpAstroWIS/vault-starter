# scripts/enrich_pkg/add_concept_aliases.py
"""Add CamelCase-tag aliases to EXISTING concept notes whose readable title
differs from the tag (e.g. add alias `GravitationalWaves`/`GW` to the existing
note `Gravitational waves`). This makes the tag resolve to the readable note so
summaries can link the readable name.

Additive and idempotent: merges into any existing `aliases:` block, preserves
all other frontmatter verbatim. Run from scripts/:

    python3 -m enrich_pkg.add_concept_aliases [--dry-run]
"""
import re
import sys
from collections import defaultdict

from . import concepts, parse
from newpaper_pkg import config


def _targets() -> dict:
    """existing-note-title -> sorted aliases to ensure, for tags whose readable
    title is an existing note but differs from the tag spelling."""
    notes = concepts.existing_notes()
    out = defaultdict(set)
    for tag, title in concepts.vocabulary(3).items():
        if tag == title:
            continue
        if concepts._norm(title) in notes:   # title is a real note
            out[notes[concepts._norm(title)]].add(tag)
    return {t: sorted(v) for t, v in out.items()}


def _insert_aliases(fm: str, additions: list[str]) -> str:
    """Merge `additions` into the frontmatter's aliases block (creating it after
    the `title:` line if absent). Returns the new frontmatter text."""
    existing = parse._block_list(fm, "aliases")
    to_add = [a for a in additions if a not in existing]
    if not to_add:
        return fm
    lines = fm.splitlines()
    if existing or any(re.match(r"^aliases:\s*$", ln) for ln in lines):
        # append into existing aliases block
        out, in_block, done = [], False, False
        for ln in lines:
            if re.match(r"^aliases:\s*$", ln):
                in_block = True
                out.append(ln)
                continue
            if in_block and not done and not re.match(r"^\s+-\s+", ln):
                out += [f"  - {a}" for a in to_add]
                done = True
                in_block = False
            out.append(ln)
        if in_block and not done:  # block ran to end of fm
            out += [f"  - {a}" for a in to_add]
        return "\n".join(out)
    # no aliases block: insert one right after the title: line (or at top)
    out, inserted = [], False
    for ln in lines:
        out.append(ln)
        if not inserted and re.match(r"^title:\s*", ln):
            out += ["aliases:"] + [f"  - {a}" for a in to_add]
            inserted = True
    if not inserted:
        out = ["aliases:"] + [f"  - {a}" for a in to_add] + lines
    return "\n".join(out)


def main(dry_run: bool = False) -> None:
    changed = []
    for title, adds in sorted(_targets().items()):
        path = config.NOTES_DIR / f"{title}.md"
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        fm, body = parse.split(text)
        if not fm:
            continue
        new_fm = _insert_aliases(fm, adds)
        if new_fm == fm:
            continue
        if not dry_run:
            path.write_text(f"---\n{new_fm}\n---\n{body}", encoding="utf-8")
        changed.append((title, adds))
    verb = "would update" if dry_run else "updated"
    print(f"{verb} {len(changed)} existing notes with aliases:")
    for title, adds in changed:
        print(f"  {title}  +aliases {adds}")


if __name__ == "__main__":
    main(dry_run="--dry-run" in sys.argv)
