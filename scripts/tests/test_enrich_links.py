# scripts/tests/test_enrich_links.py
from enrich_pkg import links

VALID = {"Vance and Author (2017) - x", "AMRF", "WD 1145+017"}

def test_valid_link_preserved():
    out, n = links.clean_links("see [[AMRF]] method", VALID)
    assert out == "see [[AMRF]] method"
    assert n == 0

def test_invalid_plain_link_unwrapped():
    out, n = links.clean_links("the [[Made Up Note]] here", VALID)
    assert out == "the Made Up Note here"
    assert n == 1

def test_invalid_aliased_link_uses_alias():
    out, n = links.clean_links("see [[Nonexistent Paper|Smith 2020]] now", VALID)
    assert out == "see Smith 2020 now"
    assert n == 1

def test_valid_aliased_link_preserved():
    out, n = links.clean_links("see [[Vance and Author (2017) - x|MH17]]", VALID)
    assert out == "see [[Vance and Author (2017) - x|MH17]]"
    assert n == 0

def test_target_with_heading_validated_on_title():
    out, n = links.clean_links("[[AMRF#Definition|AMRF]]", VALID)
    assert out == "[[AMRF#Definition|AMRF]]"
    assert n == 0

def test_clean_record_cleans_all_text_fields():
    rec = {
        "tl_dr": "x [[Bad]] y", "key_result": "[[AMRF]] ok",
        "key_numbers": "n", "method": "m", "caveats": "[[AlsoBad|c]]",
        "relevance": None,
        "see_also": [{"title": "Vance and Author (2017) - x", "why": "see [[Bad2]]"}],
        "new_tags": ["WD"],
    }
    total = links.clean_record(rec, VALID)
    assert rec["tl_dr"] == "x Bad y"
    assert rec["key_result"] == "[[AMRF]] ok"
    assert rec["caveats"] == "c"
    assert rec["see_also"][0]["why"] == "see Bad2"
    assert rec["see_also"][0]["title"] == "Vance and Author (2017) - x"  # title untouched
    assert total == 3
