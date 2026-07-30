# scripts/enrich_pkg/tagreport.py
"""Diff tag vocabulary before/after the run; suggest merges (pure)."""


def diff(before: dict, after: dict) -> dict:
    new = {t: c for t, c in after.items() if t not in before}
    suggestions = []
    for t in new:
        for existing in before:
            if t == existing:
                continue
            if t.lower() == existing.lower() or t.lower().replace(" ", "") == existing.lower().replace(" ", ""):
                suggestions.append({"from": t, "into": existing, "reason": "case/space variant"})
                break
    return {"new": new, "merge_suggestions": suggestions}


def render(before: dict, after: dict) -> str:
    rep = diff(before, after)
    lines = ["# Tag report\n", f"## New tags introduced ({len(rep['new'])})\n"]
    for t, c in sorted(rep["new"].items(), key=lambda x: (-x[1], x[0])):
        lines.append(f"- `{t}` ({c})")
    lines.append("\n## Suggested merges (approve manually)\n")
    if not rep["merge_suggestions"]:
        lines.append("- none")
    for s in rep["merge_suggestions"]:
        lines.append(f"- `{s['from']}` → `{s['into']}` ({s['reason']})")
    return "\n".join(lines) + "\n"
