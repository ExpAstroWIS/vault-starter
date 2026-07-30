from kb_pkg.model import Chunk
from kb_pkg.store import Store


def _chunk(cid, sid, stype="paper", text="t", author="Doe", page=1, note=None):
    return Chunk(
        chunk_id=cid, source_id=sid, source_type=stype, text=text,
        title="T", author=author, page_start=page, page_end=page,
        section=None, note_path=note,
    )


def test_upsert_and_search(tmp_path):
    st = Store(tmp_path / "idx")
    chunks = [_chunk("a#0", "a", text="alpha"), _chunk("a#1", "a", text="beta")]
    vecs = [[1.0, 0.0], [0.0, 1.0]]
    st.upsert(chunks, vecs)
    hits = st.search([1.0, 0.0], k=1)
    assert hits[0]["text"] == "alpha"
    assert hits[0]["source_id"] == "a"
    assert hits[0]["note_path"] is None  # sentinel converted back


def test_upsert_replaces_same_source(tmp_path):
    st = Store(tmp_path / "idx")
    st.upsert([_chunk("a#0", "a", text="old")], [[1.0, 0.0]])
    st.upsert([_chunk("a#0", "a", text="new")], [[1.0, 0.0]])
    hits = st.search([1.0, 0.0], k=5)
    texts = [h["text"] for h in hits]
    assert texts == ["new"]  # old row replaced, not duplicated


def test_filter_by_source_type(tmp_path):
    st = Store(tmp_path / "idx")
    st.upsert(
        [_chunk("a#0", "a", text="paper"), _chunk("n#0", "n", stype="note", text="note", author=None, note="n.md")],
        [[1.0, 0.0], [1.0, 0.0]],
    )
    hits = st.search([1.0, 0.0], k=5, source_type="note")
    assert [h["source_type"] for h in hits] == ["note"]


def test_manifest_roundtrip(tmp_path):
    st = Store(tmp_path / "idx")
    st.write_manifest({"a": "hash1"})
    assert st.read_manifest() == {"a": "hash1"}


def test_none_page_and_author_roundtrip(tmp_path):
    st = Store(tmp_path / "idx")
    note = Chunk("n#0", "n.md", "note", "body", "T", None, None, None, "H", "n.md")
    st.upsert([note], [[1.0, 0.0]])
    hit = st.search([1.0, 0.0], k=1)[0]
    assert hit["page_start"] is None and hit["page_end"] is None
    assert hit["author"] is None
    assert hit["section"] == "H" and hit["note_path"] == "n.md"


def test_search_author_filter_with_apostrophe(tmp_path):
    st = Store(tmp_path / "idx")
    st.upsert([_chunk("a#0", "a", author="O'Brien")], [[1.0, 0.0]])
    hits = st.search([1.0, 0.0], k=5, author="O'Brien")
    assert len(hits) == 1 and hits[0]["source_id"] == "a"


def test_neighbors_returns_ordered_range(tmp_path):
    st = Store(tmp_path / "idx")
    chunks = [_chunk(f"a#{i}", "a", text=f"t{i}", page=i + 1) for i in range(3)]
    st.upsert(chunks, [[1.0, 0.0], [0.9, 0.1], [0.8, 0.2]])
    nb = st.neighbors("a", range(0, 3))
    assert [h["text"] for h in nb] == ["t0", "t1", "t2"]
