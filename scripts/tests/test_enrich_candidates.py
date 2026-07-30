# scripts/tests/test_enrich_candidates.py
from enrich_pkg import candidates

STRUCTURAL = {"Papers", "Bibtex", "AstroCoffee"}

INDEX = [
    {"stem": "A (2020) - DWD merger", "authors": ["Vance, D."], "tags": ["Papers", "WD", "DD", "Merger"]},
    {"stem": "B (2019) - DWD separation", "authors": ["Vance, D."], "tags": ["Papers", "WD", "DD"]},
    {"stem": "C (2021) - Exoplanet transit", "authors": ["Smith, J."], "tags": ["Papers", "Exoplanets"]},
    {"stem": "D (2015) - WD pollution", "authors": ["Koester, D."], "tags": ["Papers", "WD", "Pollution"]},
]

def test_ranks_by_topical_and_author_overlap():
    target = INDEX[0]
    ranked = candidates.shortlist(target, INDEX, structural=STRUCTURAL, limit=3)
    # excludes self, ranks shared-tag+author B first, exoplanet C last/absent
    assert target["stem"] not in ranked
    assert ranked[0] == "B (2019) - DWD separation"
    assert "C (2021) - Exoplanet transit" not in ranked

def test_limit_respected():
    ranked = candidates.shortlist(INDEX[3], INDEX, structural=STRUCTURAL, limit=1)
    assert len(ranked) == 1
