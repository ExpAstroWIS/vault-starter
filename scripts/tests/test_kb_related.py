"""Pure-logic tests for kb_pkg.http_server's ranking/collapsing helpers.

Deliberately avoids lancedb/sentence-transformers (a separate conda env from
the one running this test suite) — only fake dicts/vectors, no Store/Embedder
construction, no network. See scripts/kb_pkg/http_server.py's module
docstring for why those deps are deferred into functions.
"""
import pytest

from kb_pkg import http_server as hs


def test_note_title_strips_extension_and_dir():
    assert hs.note_title("sub/dir/IK Peg.md") == "IK Peg"
    assert hs.note_title("IK Peg.md") == "IK Peg"


def test_bibtex_twin_for_paper_note():
    assert hs.bibtex_twin("papers/Doe (2024) - Title.md") == "papers/Doe (2024) - Title - BibTeX.md"


def test_bibtex_twin_none_for_bibtex_note_itself():
    assert hs.bibtex_twin("papers/Doe (2024) - Title - BibTeX.md") is None


def test_bibtex_twin_none_for_non_md():
    assert hs.bibtex_twin("papers/some.pdf") is None


def test_average_vector_simple():
    assert hs.average_vector([[0.0, 2.0], [2.0, 4.0]]) == [1.0, 3.0]


def test_average_vector_single():
    assert hs.average_vector([[1.0, 1.0, 1.0]]) == [1.0, 1.0, 1.0]


def test_average_vector_requires_at_least_one():
    with pytest.raises(ValueError):
        hs.average_vector([])


def test_fallback_query_text_truncates():
    text = hs.fallback_query_text("Title", "x" * 1000, chars=10)
    assert text == "Title\n" + "x" * 10


def test_collapse_to_best_per_source_keeps_lowest_distance():
    hits = [
        {"source_id": "a.md", "score": 0.5},
        {"source_id": "a.md", "score": 0.2},
        {"source_id": "b.md", "score": 0.3},
    ]
    out = hs.collapse_to_best_per_source(hits)
    by_id = {h["source_id"]: h["score"] for h in out}
    assert by_id == {"a.md": 0.2, "b.md": 0.3}


def test_collapse_to_best_per_source_sorts_ascending():
    hits = [
        {"source_id": "b.md", "score": 0.9},
        {"source_id": "a.md", "score": 0.1},
    ]
    out = hs.collapse_to_best_per_source(hits)
    assert [h["source_id"] for h in out] == ["a.md", "b.md"]


def test_collapse_handles_none_scores():
    hits = [
        {"source_id": "a.md", "score": None},
        {"source_id": "a.md", "score": 0.4},
        {"source_id": "b.md", "score": None},
    ]
    out = hs.collapse_to_best_per_source(hits)
    by_id = {h["source_id"]: h["score"] for h in out}
    assert by_id["a.md"] == 0.4
    assert by_id["b.md"] is None


def test_filter_related_excludes_self():
    hits = [
        {"source_id": "self.md", "score": 0.1},
        {"source_id": "other.md", "score": 0.2},
    ]
    out = hs.filter_related(hits, "self.md", k=8)
    assert [h["source_id"] for h in out] == ["other.md"]


def test_filter_related_excludes_bibtex_twin():
    hits = [
        {"source_id": "papers/Doe (2024) - T.md", "score": 0.1},
        {"source_id": "papers/Doe (2024) - T - BibTeX.md", "score": 0.05},
        {"source_id": "other.md", "score": 0.2},
    ]
    out = hs.filter_related(hits, "papers/Doe (2024) - T.md", k=8)
    assert [h["source_id"] for h in out] == ["other.md"]


def test_filter_related_collapses_and_caps_at_k():
    hits = [
        {"source_id": "a.md", "score": 0.5},
        {"source_id": "a.md", "score": 0.1},
        {"source_id": "b.md", "score": 0.2},
        {"source_id": "c.md", "score": 0.3},
    ]
    out = hs.filter_related(hits, "self.md", k=2)
    assert [h["source_id"] for h in out] == ["a.md", "b.md"]


def test_to_related_payload_shapes_fields():
    hits = [
        {"source_id": "sub/n.md", "note_path": "sub/n.md", "title": "N", "score": 0.1},
        {"source_id": "no-title.md", "note_path": None, "title": None, "score": 0.2},
    ]
    out = hs.to_related_payload(hits)
    assert out[0] == {"title": "N", "path": "sub/n.md", "score": 0.1}
    assert out[1] == {"title": "no-title", "path": "no-title.md", "score": 0.2}


def test_related_finder_related_uses_injected_store_and_embedder():
    """End-to-end pure-logic path through RelatedFinder.related(), with a
    fake store/embedder standing in for lancedb/sentence-transformers."""

    class FakeTable:
        def __init__(self, rows):
            self._rows = rows

        def search(self):
            return self

        def where(self, clause):
            # only ever called with source_id = '<self>'
            return self

        def to_list(self):
            return self._rows

        def count_rows(self):
            return len(self._rows)

    class FakeStore:
        def __init__(self, chunk_rows, search_hits):
            self._chunk_rows = chunk_rows
            self._search_hits = search_hits
            self.search_calls = []

        def _table(self):
            return FakeTable(self._chunk_rows)

        def search(self, vector, k, *, source_type=None, author=None):
            self.search_calls.append((vector, k))
            return self._search_hits

    chunk_rows = [{"vector": [1.0, 0.0]}, {"vector": [0.0, 1.0]}]
    search_hits = [
        {"source_id": "self.md", "score": 0.0},
        {"source_id": "related.md", "score": 0.2, "note_path": "related.md", "title": "Related"},
    ]
    store = FakeStore(chunk_rows, search_hits)
    finder = hs.RelatedFinder(store=store)

    out = finder.related("obsidian/self.md", k=5)

    assert out == [{"title": "Related", "path": "related.md", "score": 0.2}]
    # averaged the two chunk vectors before searching
    assert store.search_calls[0][0] == [0.5, 0.5]


def test_related_finder_chunk_count_reads_table():
    class FakeTable:
        def count_rows(self):
            return 42

    class FakeStore:
        def _table(self):
            return FakeTable()

    finder = hs.RelatedFinder(store=FakeStore())
    assert finder.chunk_count() == 42


def test_related_finder_chunk_count_zero_when_no_table():
    class FakeStore:
        def _table(self):
            return None

    finder = hs.RelatedFinder(store=FakeStore())
    assert finder.chunk_count() == 0
