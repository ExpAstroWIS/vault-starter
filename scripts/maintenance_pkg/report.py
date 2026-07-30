"""Assemble the maintenance report consumed by the skill."""
import argparse
import json

from . import state, scan, checks


def build_report(full: bool) -> dict:
    if full:
        notes = scan.all_notes()
        last_run = None
        mode = "full"
    else:
        last_run = state.load_last_run()
        notes = scan.changed_since(last_run)
        mode = "incremental"

    in_scope = [scan.classify_note(p) for p in notes]

    legit = checks.legitimate_targets()
    findings = []
    for p in notes:
        findings += checks.broken_links(p, legit)
        findings += checks.frontmatter_issues(p)
    findings += checks.integrity_issues(notes)
    findings += checks.misfiled_tasks(notes)
    findings += checks.orphans(notes)

    return {"mode": mode, "last_run": last_run,
            "in_scope": in_scope, "consistency": findings}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="maintenance_pkg")
    ap.add_argument("--full", action="store_true",
                    help="process the whole vault, ignoring the last-run timestamp")
    args = ap.parse_args(argv)
    print(json.dumps(build_report(args.full), ensure_ascii=False, indent=2))
    return 0
