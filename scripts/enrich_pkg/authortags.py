# scripts/enrich_pkg/authortags.py
"""Deterministic author-surname tags for a paper note.

Rule (per user): tag the FIRST author always; tag the configured user surname
if she is anywhere in the author list; tag any OTHER author whose surname
already exists in the vocabulary. Author tags are bare surnames.
"""


def surname(author: str) -> str:
    a = author.strip()
    if "," in a:
        return a.split(",", 1)[0].strip()
    parts = a.split()
    return parts[-1] if parts else a


def select(authors: list[str], vocabulary: set, special_surname: str = "") -> list[str]:
    if not authors:
        return []
    surnames = [surname(a) for a in authors]
    chosen = [surnames[0]]  # first author, always
    for s in surnames[1:]:
        if (special_surname and s == special_surname) or s in vocabulary:
            chosen.append(s)
    seen, out = set(), []
    for s in chosen:
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out
