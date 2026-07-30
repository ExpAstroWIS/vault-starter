# tools/sync_lib.py
"""Library behind sync-from-vault.py: copy-plan, generalization rules, privacy gate.

Runs only on the maintainer's machine (PyYAML allowed). Read-only w.r.t. the vault.
"""
from pathlib import Path
import re
import shutil

import yaml

TEXT_SUFFIXES = {".md", ".py", ".yaml", ".yml", ".json", ".txt", ".css", ".base", ".js"}


def load_rules(path: Path) -> list[tuple[str, str]]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return [(r["find"], r["replace"]) for r in data.get("rules", [])]


def load_denylist(path: Path) -> list[str]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


def apply_rules(text: str, rules: list[tuple[str, str]]) -> str:
    for find, replace in rules:
        text = text.replace(find, replace)
    return text


def _matches_any(rel: Path, patterns: list[str]) -> bool:
    s = str(rel).replace("\\", "/")
    return any(s == p or s.startswith(p + "/") for p in patterns)


def plan_copies(manifest: dict, vault: Path) -> tuple[list[dict], list[str]]:
    """Return (plans, missing) — missing lists copy entries absent from the vault."""
    strip = manifest.get("strip", []) + ["__pycache__", ".pytest_cache"]
    flag = manifest.get("flag", [])
    plans = []
    missing = []
    for entry in manifest.get("copy", []):
        src_root = vault / entry
        if not src_root.exists():
            missing.append(entry)
            continue
        files = [src_root] if src_root.is_file() else sorted(src_root.rglob("*"))
        for src in files:
            if not src.is_file():
                continue
            rel = src.relative_to(vault)
            if _matches_any(rel, strip) or "__pycache__" in rel.parts:
                continue
            plans.append({"src": src, "dest": rel, "flagged": _matches_any(rel, flag)})
    return plans, missing


def run_sync(manifest: dict, vault: Path, template: Path, rules) -> dict:
    plans, missing = plan_copies(manifest, vault)
    report = {"copied": [], "flagged": [], "skipped_binary": [], "missing": missing}
    for p in plans:
        dest = template / p["dest"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        if p["src"].suffix.lower() in TEXT_SUFFIXES:
            dest.write_text(apply_rules(p["src"].read_text(encoding="utf-8"), rules),
                            encoding="utf-8")
        else:
            shutil.copy2(p["src"], dest)
            report["skipped_binary"].append(p["dest"])
        report["copied"].append(p["dest"])
        if p["flagged"]:
            report["flagged"].append(p["dest"])
    return report


def _compile_denylist(denylist: list[str]) -> list[tuple[str, re.Pattern]]:
    # Word-boundary, case-insensitive matching: short surnames (e.g. "Vex") must
    # not false-positive inside words ("convex"). Lookarounds instead of
    # \b so entries ending in non-word chars (e.g. "O'Hara") still anchor correctly.
    return [(bad, re.compile(r"(?<!\w)" + re.escape(bad) + r"(?!\w)", re.IGNORECASE))
            for bad in denylist]


def scan_text(text: str, denylist: list[str]) -> list[str]:
    """Denylist entries that appear in `text` (same word-boundary,
    case-insensitive semantics as privacy_scan). Used for the git-history scan."""
    return [bad for bad, pattern in _compile_denylist(denylist) if pattern.search(text)]


def privacy_scan(root: Path, denylist: list[str], skip_dirs: set[str]) -> list[tuple[Path, str]]:
    patterns = _compile_denylist(denylist)
    hits = []
    for f in sorted(root.rglob("*")):
        if not f.is_file() or set(f.relative_to(root).parts) & skip_dirs:
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue  # binary — names shouldn't survive in binaries we ship
        for bad, pattern in patterns:
            if pattern.search(text):
                hits.append((f, bad))
                break
    return hits
