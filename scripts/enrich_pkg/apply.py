# scripts/enrich_pkg/apply.py
"""Apply enrichment records (JSONL) to notes. Usage:
    cd scripts && python3 -m enrich_pkg.apply <records.jsonl>

Idempotent: notes already enriched are skipped. To regenerate, git-checkout
the note first, then re-apply. Author-surname tags are added deterministically
(see authortags.py), unioned with the agent's topical tags.
"""
import json
import sys
from pathlib import Path

import personal
from . import edit, parse, authortags, links
from newpaper_pkg import config

_INDEX = config.VAULT_ROOT / "docs/superpowers/specs/.paper-index.json"


def _vocabulary() -> set:
    if _INDEX.exists():
        data = json.loads(_INDEX.read_text(encoding="utf-8"))
        return set(data.get("vocabulary", {}))
    return set()


def _merge_author_tags(text: str, rec: dict, vocab: set) -> None:
    authors = parse.fields(text)["authors"]
    auto = authortags.select(authors, vocab, special_surname=personal.author_surname())
    merged = list(rec.get("new_tags", []))
    for t in auto:
        if t not in merged:
            merged.append(t)
    rec["new_tags"] = merged


def run(jsonl_path: Path) -> dict:
    vocab = _vocabulary()
    valid = links.valid_targets()
    changed, skipped, errors = [], [], []
    stripped_total = 0
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        rec = json.loads(line)
        note = config.VAULT_ROOT / rec["file"]
        if not note.exists():
            errors.append((rec.get("file"), "missing note"))
            continue
        try:
            _merge_author_tags(note.read_text(encoding="utf-8"), rec, vocab)
            stripped_total += links.clean_record(rec, valid)
            if edit.apply_to_file(note, rec):
                changed.append(rec["file"])
            else:
                skipped.append(rec["file"])
        except Exception as e:  # noqa: BLE001 - report and continue
            errors.append((rec["file"], str(e)))
    return {"changed": changed, "skipped": skipped, "errors": errors, "stripped_links": stripped_total}


if __name__ == "__main__":
    res = run(Path(sys.argv[1]))
    print(f"changed={len(res['changed'])} skipped={len(res['skipped'])} errors={len(res['errors'])} stripped_links={res['stripped_links']}")
    for f, e in res["errors"]:
        print(f"  ERROR {f}: {e}")
