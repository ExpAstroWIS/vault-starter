#!/usr/bin/env python3
"""Regenerate this template repo from the maintainer's vault.

Usage:  python sync-from-vault.py --vault /path/to/notebook [--check] [--history]

Reads generalization rules + privacy denylist from <vault>/.claude/sync/.
--check runs only the privacy gate on the current tree.
--history additionally scans the full git history (git log -p --all) of this
template repo against the denylist — run it after any history rewrite.
Read-only with respect to the vault. Exits non-zero if the privacy gate fails.
"""
import argparse
import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
import sync_lib

TEMPLATE = Path(__file__).resolve().parent
SKIP_SCAN = {".git"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True, type=Path)
    ap.add_argument("--check", action="store_true", help="privacy gate only")
    ap.add_argument("--history", action="store_true",
                    help="also scan the template's full git history against the denylist")
    args = ap.parse_args()

    denylist = sync_lib.load_denylist(args.vault / ".claude/sync/denylist.txt")
    if not args.check:
        manifest = yaml.safe_load((TEMPLATE / "sync-manifest.yaml").read_text(encoding="utf-8"))
        rules = sync_lib.load_rules(args.vault / ".claude/sync/rules.yaml")
        report = sync_lib.run_sync(manifest, args.vault, TEMPLATE, rules)
        print(f"copied {len(report['copied'])} files "
              f"({len(report['skipped_binary'])} binary, rules not applied)")
        for entry in report["missing"]:
            print(f"WARNING: copy entry not found: {entry}")
        for f in report["flagged"]:
            print(f"  REVIEW: {f}")

    hits = sync_lib.privacy_scan(TEMPLATE, denylist, SKIP_SCAN)
    for f, bad in hits:
        print(f"  PRIVACY: {f.relative_to(TEMPLATE)} contains a denylisted string ({bad[:2]}…)")
    if hits:
        print("PRIVACY GATE FAILED — fix rules.yaml or strip the file, then re-run.")
        return 1
    print("privacy gate: clean")

    if args.history:
        log = subprocess.run(
            ["git", "log", "-p", "--all"],
            cwd=TEMPLATE, capture_output=True, text=True, errors="replace", check=True,
        ).stdout
        bad = sync_lib.scan_text(log, denylist)
        for b in bad:
            print(f"  HISTORY: denylisted string in git history ({b[:2]}…)")
        if bad:
            print("HISTORY SCAN FAILED — the string survives in a past commit; "
                  "rewrite history, then re-run.")
            return 1
        print("history scan: clean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
