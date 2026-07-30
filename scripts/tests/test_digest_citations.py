from digest_pkg import citations


def test_build_citations_query_single_bibcode():
    q = citations.build_citations_query(["2020ApJ...1A"], "2026-04-01")
    assert q == "citations(bibcode:2020ApJ...1A) AND entdate:[2026-04-01 TO NOW]"


def test_build_citations_query_multiple_bibcodes_ored():
    q = citations.build_citations_query(["A", "B", "C"], "2026-01-01")
    assert "citations(bibcode:A OR bibcode:B OR bibcode:C)" in q
    assert "entdate:[2026-01-01 TO NOW]" in q


def test_attribute_citations_intersects_and_preserves_reference_order():
    mine = {"X", "Y", "Z"}
    reference = ["A", "Y", "B", "X"]
    assert citations.attribute_citations(reference, mine) == ["Y", "X"]


def test_attribute_citations_no_overlap():
    assert citations.attribute_citations(["A", "B"], {"X", "Y"}) == []


def test_attribute_citations_empty_reference():
    assert citations.attribute_citations([], {"X"}) == []


def test_to_result_shapes_doc_with_cites():
    doc = {
        "bibcode": "2026arXiv999999Z",
        "title": ["Citing Paper"],
        "author": ["A, One", "B, Two"],
        "pubdate": "2026-05-00",
    }
    result = citations._to_result(doc, ["2020ApJ...1A"])
    assert result == {
        "bibcode": "2026arXiv999999Z",
        "title": "Citing Paper",
        "authors": ["A, One", "B, Two"],
        "pubdate": "2026-05-00",
        "cites": ["2020ApJ...1A"],
    }


def test_to_result_missing_title_defaults_to_empty_string():
    result = citations._to_result({"bibcode": "B"}, [])
    assert result["title"] == ""
    assert result["authors"] == []
