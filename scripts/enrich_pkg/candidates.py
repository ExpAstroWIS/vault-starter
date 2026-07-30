# scripts/enrich_pkg/candidates.py
"""Rank other notes as See-also candidates by topical + author overlap (pure)."""


def _score(a: dict, b: dict, structural: set) -> float:
    a_tags = {t for t in a.get("tags", []) if t not in structural and "," not in t}
    b_tags = {t for t in b.get("tags", []) if t not in structural and "," not in t}
    tag_overlap = len(a_tags & b_tags)
    author_overlap = len(set(a.get("authors", [])) & set(b.get("authors", [])))
    # topical similarity dominates; shared authorship is a secondary boost
    return 2.0 * tag_overlap + 1.0 * author_overlap


def shortlist(target: dict, index: list[dict], structural: set, limit: int = 25) -> list[str]:
    """Return up to `limit` candidate note stems, best first, excluding target.

    Only candidates with a positive overlap score are returned.
    """
    scored = []
    for other in index:
        if other["stem"] == target["stem"]:
            continue
        s = _score(target, other, structural)
        if s > 0:
            scored.append((s, other["stem"]))
    # sort by score desc, then stem for determinism
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [stem for _, stem in scored[:limit]]
