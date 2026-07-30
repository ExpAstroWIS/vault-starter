from digest_pkg import dedupe

_BIBTEX = """\
@ARTICLE{2014LRR....17....3P,
       author = {{Postnov}, Konstantin A.},
        title = "{The Evolution of Compact Binary Star Systems}",
         year = 2014,
archivePrefix = {arXiv},
       eprint = {1403.4754},
       adsurl = {https://ui.adsabs.harvard.edu/abs/2014LRR....17....3P},
}
"""

_BIBTEX_NO_EPRINT = """\
@ARTICLE{2016PhRvL.116f1102A,
        title = "{Observation of Gravitational Waves}",
         year = 2016,
       adsurl = {https://ui.adsabs.harvard.edu/abs/2016PhRvL.116f1102A},
}
"""


def test_extract_identifiers_both_present():
    bibcode, arxiv_id = dedupe.extract_identifiers(_BIBTEX)
    assert bibcode == "2014LRR....17....3P"
    assert arxiv_id == "1403.4754"


def test_extract_identifiers_missing_eprint():
    bibcode, arxiv_id = dedupe.extract_identifiers(_BIBTEX_NO_EPRINT)
    assert bibcode == "2016PhRvL.116f1102A"
    assert arxiv_id is None


def test_vault_identifiers_collects_across_notes():
    bibcodes, arxiv_ids = dedupe.vault_identifiers([_BIBTEX, _BIBTEX_NO_EPRINT])
    assert bibcodes == {"2014LRR....17....3P", "2016PhRvL.116f1102A"}
    assert arxiv_ids == {"1403.4754"}


def test_normalize_title_strips_punctuation_and_case():
    assert dedupe.normalize_title("The Evolution of Compact Binary Star Systems") == \
        dedupe.normalize_title("the evolution of compact binary-star systems!")


def test_title_in_filenames_matches_after_author_prefix():
    names = ["Postnov and Yungelson (2014) - The Evolution of Compact Binary Star Systems.md"]
    assert dedupe.title_in_filenames("The Evolution of Compact Binary Star Systems", names)


def test_title_in_filenames_no_match():
    names = ["Postnov and Yungelson (2014) - The Evolution of Compact Binary Star Systems.md"]
    assert not dedupe.title_in_filenames("A Completely Different Paper", names)


def test_title_in_filenames_handles_no_separator():
    assert not dedupe.title_in_filenames("Some Title", ["BibTeX only stem.md"])


def test_is_in_vault_by_bibcode():
    assert dedupe.is_in_vault(
        "2014LRR....17....3P", None, "Unrelated title", {"2014LRR....17....3P"}, set(), []
    )


def test_is_in_vault_by_arxiv_id():
    assert dedupe.is_in_vault(
        None, "1403.4754", "Unrelated title", set(), {"1403.4754"}, []
    )


def test_is_in_vault_by_title_fallback():
    names = ["Postnov and Yungelson (2014) - The Evolution of Compact Binary Star Systems.md"]
    assert dedupe.is_in_vault(
        None, None, "The Evolution of Compact Binary Star Systems", set(), set(), names
    )


def test_is_in_vault_false_when_new():
    assert not dedupe.is_in_vault(
        "2026arXiv999999Z", "2607.00001", "Brand New Paper", set(), set(), []
    )


def test_dedupe_candidates_drops_known_and_keeps_new():
    candidates = [
        {"bibcode": "2014LRR....17....3P", "arxiv_id": "1403.4754", "title": "Known paper"},
        {"bibcode": "2026arXiv999999Z", "arxiv_id": "2607.00001", "title": "New paper"},
    ]
    kept = dedupe.dedupe_candidates(candidates, [_BIBTEX], [])
    assert [c["title"] for c in kept] == ["New paper"]
