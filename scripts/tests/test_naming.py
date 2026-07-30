from newpaper_pkg import naming


def test_surname_simple():
    assert naming.surname("Andrews, Jeff J.") == "Andrews"

def test_surname_multiword():
    assert naming.surname("Arca Sedda, M.") == "Arca Sedda"

def test_surname_hyphen():
    assert naming.surname("Amaro-Seoane, P.") == "Amaro-Seoane"

def test_surname_no_comma():
    assert naming.surname("Einstein") == "Einstein"

def test_author_prefix_one():
    assert naming.author_prefix(["Agol, E."]) == "Agol"

def test_author_prefix_two():
    assert naming.author_prefix(["Andrews, J.", "Kalogera, V."]) == "Andrews and Kalogera"

def test_author_prefix_three_plus():
    assert naming.author_prefix(["Andrews, J.", "A, B.", "C, D."]) == "Andrews et al"


def test_tag_token_strips_spaces():
    assert naming.tag_token("Arca Sedda") == "ArcaSedda"

def test_tag_token_keeps_hyphen():
    assert naming.tag_token("Amaro-Seoane") == "Amaro-Seoane"

def test_base_tags_first_author_only():
    tags = naming.base_tags(["Agol, E.", "Other, X."])
    assert tags == ["Papers", "Agol"]

def test_base_tags_special_surname_param():
    tags = naming.base_tags(["Vance, Dan", "Author, Jane"], special_surname="Author")
    assert tags == ["Papers", "Vance", "Author"]


def test_base_tags_no_special_when_unset():
    tags = naming.base_tags(["Vance, Dan", "Author, Jane"], special_surname="")
    assert tags == ["Papers", "Vance"]


def test_base_no_letter():
    assert naming.base("Andrews et al", 2015) == "Andrews et al (2015)"

def test_base_with_letter():
    assert naming.base("Arcavi et al", 2017, "b") == "Arcavi et al (2017b)"

def test_note_filename_replaces_colon():
    stem = "Amaro-Seoane et al (2013) - eLISA: Astrophysics and cosmology"
    assert naming.note_filename(stem) == "Amaro-Seoane et al (2013) - eLISA_ Astrophysics and cosmology.md"

def test_note_filename_replaces_slash():
    assert naming.note_filename("X (2020) - A/B test") == "X (2020) - A_B test.md"

def test_pdf_filename_keeps_colon():
    stem = "Amaro-Seoane et al (2013) - eLISA: Astrophysics and cosmology"
    assert naming.pdf_filename(stem) == "Amaro-Seoane et al (2013) - eLISA: Astrophysics and cosmology.pdf"

def test_pdf_filename_replaces_slash():
    assert naming.pdf_filename("X (2020) - A/B test") == "X (2020) - A_B test.pdf"

def test_needs_alias_true_for_colon():
    assert naming.needs_alias("X (2020) - eLISA: Astro") is True

def test_needs_alias_false_for_plain():
    assert naming.needs_alias("X (2020) - Plain title") is False
