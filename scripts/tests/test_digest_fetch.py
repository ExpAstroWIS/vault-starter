import personal

from digest_pkg import fetch


def test_topics_prefers_vault_config_topic_queries(monkeypatch):
    monkeypatch.setattr(personal, "topic_queries", lambda: ['abs:"pulsars"', "magnetars"])
    assert fetch._topics() == ['abs:"pulsars"', "magnetars"]


def test_topics_falls_back_to_builtin_when_unset(monkeypatch):
    monkeypatch.setattr(personal, "topic_queries", lambda: [])
    assert fetch._topics() == fetch.TOPIC_QUERIES


def test_fetch_all_queries_configured_topics(monkeypatch):
    monkeypatch.setattr(personal, "topic_queries", lambda: ["q1", "q2"])
    seen = []

    def fake_search(topic, days, rows):
        seen.append(topic)
        return []

    monkeypatch.setattr(fetch, "search_topic", fake_search)
    assert fetch.fetch_all(7) == []
    assert seen == ["q1", "q2"]


def test_fetch_all_queries_builtin_topics_when_unset(monkeypatch):
    monkeypatch.setattr(personal, "topic_queries", lambda: [])
    seen = []
    monkeypatch.setattr(fetch, "search_topic", lambda t, d, r: seen.append(t) or [])
    fetch.fetch_all(7)
    assert seen == fetch.TOPIC_QUERIES


def test_build_query_includes_topic_and_date_window():
    q = fetch.build_query("white dwarfs", 7)
    assert "(white dwarfs)" in q
    assert "entdate:[NOW-7DAYS TO NOW]" in q
    assert "collection:astronomy" in q
    assert "bibstem:(arXiv) OR property:refereed" in q


def test_extract_arxiv_id_present():
    doc = {"identifier": ["arXiv:2507.01234", "10.1234/foo"]}
    assert fetch._extract_arxiv_id(doc) == "2507.01234"


def test_extract_arxiv_id_case_insensitive_prefix():
    doc = {"identifier": ["ARXIV:2507.01234"]}
    assert fetch._extract_arxiv_id(doc) == "2507.01234"


def test_extract_arxiv_id_absent():
    doc = {"identifier": ["10.1234/foo"]}
    assert fetch._extract_arxiv_id(doc) is None


def test_extract_arxiv_id_no_identifier_field():
    assert fetch._extract_arxiv_id({}) is None


def test_to_candidate_truncates_authors_and_counts_all():
    doc = {
        "bibcode": "2026arXiv999999Z",
        "title": ["A Paper"],
        "author": ["A, One", "B, Two", "C, Three", "D, Four"],
        "abstract": "  spaced abstract  ",
        "pubdate": "2026-07-00",
        "identifier": ["arXiv:2607.00001"],
    }
    c = fetch._to_candidate(doc, "white dwarfs")
    assert c["authors"] == ["A, One", "B, Two", "C, Three"]
    assert c["author_count"] == 4
    assert c["abstract"] == "spaced abstract"
    assert c["matched_topics"] == ["white dwarfs"]
    assert c["arxiv_id"] == "2607.00001"


def test_merge_unions_matched_topics_for_same_bibcode():
    candidates = [
        {"bibcode": "X", "arxiv_id": "1", "title": "T", "matched_topics": ["a"]},
        {"bibcode": "X", "arxiv_id": "1", "title": "T", "matched_topics": ["b"]},
    ]
    merged = fetch._merge(candidates)
    assert len(merged) == 1
    assert merged[0]["matched_topics"] == ["a", "b"]


def test_merge_keeps_distinct_papers_separate():
    candidates = [
        {"bibcode": "X", "arxiv_id": "1", "title": "T1", "matched_topics": ["a"]},
        {"bibcode": "Y", "arxiv_id": "2", "title": "T2", "matched_topics": ["a"]},
    ]
    merged = fetch._merge(candidates)
    assert len(merged) == 2


def test_merge_falls_back_to_title_when_no_ids():
    candidates = [
        {"bibcode": None, "arxiv_id": None, "title": "Same Title", "matched_topics": ["a"]},
        {"bibcode": None, "arxiv_id": None, "title": "Same Title", "matched_topics": ["b"]},
    ]
    merged = fetch._merge(candidates)
    assert len(merged) == 1
    assert merged[0]["matched_topics"] == ["a", "b"]
