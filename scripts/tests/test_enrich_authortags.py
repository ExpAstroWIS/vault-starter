# scripts/tests/test_enrich_authortags.py
from enrich_pkg import authortags

def test_surname_from_comma_form():
    assert authortags.surname("Vance, Dan") == "Vance"
    assert authortags.surname("Hale-Ross, Sagi") == "Hale-Ross"

def test_surname_from_plain_form():
    assert authortags.surname("Edward Agol") == "Agol"

def test_first_author_always_included_even_if_new():
    # Abbott not in vocabulary, but first author -> still tagged
    assert authortags.select(["Abbott, B. P.", "Smith, J."], vocabulary=set()) == ["Abbott"]

def test_special_surname_tagged_when_anywhere():
    out = authortags.select(["Vance, Dan", "Author, Jane"], vocabulary=set(),
                            special_surname="Author")
    assert out == ["Vance", "Author"]


def test_no_special_surname_by_default():
    out = authortags.select(["Vance, Dan", "Author, Jane"], vocabulary=set())
    assert out == ["Vance"]

def test_other_authors_only_if_in_vocabulary():
    out = authortags.select(["Tamuz, O.", "Harlow, T.", "Zucker, S."], vocabulary={"Harlow"})
    # Tamuz (first) + Harlow (in vocab); Zucker excluded (not in vocab, not first, not Author)
    assert out == ["Tamuz", "Harlow"]

def test_empty_authors():
    assert authortags.select([], vocabulary={"X"}) == []
