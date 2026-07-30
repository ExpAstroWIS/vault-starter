# scripts/tests/test_enrich_linkcase.py
from enrich_pkg import linkcase


def test_lowercases_common_noun_midsentence():
    out, n = linkcase.fix_text("fix a [[White dwarf]] mass")
    assert out == "fix a [[White dwarf|white dwarf]] mass"
    assert n == 1


def test_keeps_sentence_initial_capital():
    out, n = linkcase.fix_text("[[White dwarf]] cooling is slow.")
    assert out == "[[White dwarf]] cooling is slow."
    assert n == 0


def test_keeps_acronym():
    out, n = linkcase.fix_text("the [[DA]] sample and [[IFMR]] slope")
    assert n == 0


def test_keeps_proper_noun():
    out, n = linkcase.fix_text("from [[Gaia]] data and [[Milky Way]] disc")
    assert n == 0


def test_preserves_existing_lowercase_alias():
    out, n = linkcase.fix_text("via [[White dwarf|white dwarfs]] here")
    assert n == 0


def test_lowercases_existing_capital_alias_midsentence():
    out, n = linkcase.fix_text("the [[Common envelope|Common envelope]] phase")
    assert out == "the [[Common envelope|common envelope]] phase"
    assert n == 1


def test_after_colon_is_sentence_initial():
    out, n = linkcase.fix_text("> - **Key result:** [[Accretion]] of debris")
    assert n == 0


def test_keeps_paper_author_link_midsentence():
    out, n = linkcase.fix_text("as shown by [[Lasky et al (2016) - GW memory]] here")
    assert n == 0
    out2, n2 = linkcase.fix_text("see [[Vance and Author (2017) - SPY|Vance & Author]] now")
    assert n2 == 0
