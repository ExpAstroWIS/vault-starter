from kb_pkg.model import Chunk
from kb_pkg.search import Searcher
from kb_pkg.store import Store


class FakeEmbedder:
    def embed_query(self, q):
        return [1.0, 0.0]


def _seed(tmp_path):
    st = Store(tmp_path / "idx")
    chunks = [
        Chunk("a#0", "a", "paper", "white dwarf masses", "A", "Doe", 3, 3, None, None),
        Chunk("a#1", "a", "paper", "unrelated methods", "A", "Doe", 4, 4, None, None),
    ]
    st.upsert(chunks, [[1.0, 0.0], [0.9, 0.1]])
    return st


def test_search_returns_hits_with_page(tmp_path):
    st = _seed(tmp_path)
    s = Searcher(st, FakeEmbedder())
    hits = s.search("white dwarf", k=2)
    assert hits[0]["page_start"] == 3
    assert hits[0]["text"] == "white dwarf masses"


def test_reranker_reorders(tmp_path):
    st = _seed(tmp_path)

    class FakeReranker:
        def predict(self, pairs):
            # score the "unrelated methods" passage highest
            return [1.0 if "unrelated" in text else 0.0 for _q, text in pairs]

    s = Searcher(st, FakeEmbedder(), reranker=FakeReranker())
    hits = s.search("white dwarf", k=2)
    assert hits[0]["text"] == "unrelated methods"


def test_get_neighbors(tmp_path):
    st = _seed(tmp_path)
    s = Searcher(st, FakeEmbedder())
    nb = s.get_neighbors("a", ordinal=0, radius=1)
    assert [h["text"] for h in nb] == ["white dwarf masses", "unrelated methods"]
