from kb_pkg import server


def test_format_hit_paper_single_page():
    hit = {"text": "t", "source_type": "paper", "source_id": "a", "title": "Stars",
           "author": "Doe", "page_start": 5, "page_end": 5, "section": None,
           "note_path": None, "score": 0.1}
    out = server._format_hit(hit)
    assert out["page"] == "p.5"
    assert "Doe" in out["source"] and "Stars" in out["source"]


def test_format_hit_paper_page_range():
    hit = {"text": "t", "source_type": "paper", "source_id": "a", "title": "Stars",
           "author": "Doe", "page_start": 5, "page_end": 6, "section": None,
           "note_path": None, "score": 0.1}
    assert server._format_hit(hit)["page"] == "pp.5–6"


def test_format_hit_note_uses_path_and_no_page():
    hit = {"text": "t", "source_type": "note", "source_id": "sub/n.md", "title": "N",
           "author": None, "page_start": None, "page_end": None, "section": "Section A",
           "note_path": "sub/n.md", "score": 0.1}
    out = server._format_hit(hit)
    assert out["page"] is None
    assert out["source"] == "sub/n.md"
    assert out["section"] == "Section A"


def test_search_notebook_uses_injected_searcher(monkeypatch):
    class FakeSearcher:
        def search(self, query, k=None, *, source_type=None, author=None):
            return [{"text": "hi", "source_type": "note", "source_id": "n.md",
                     "title": "N", "author": None, "page_start": None, "page_end": None,
                     "section": None, "note_path": "n.md", "score": 0.2}]
    monkeypatch.setattr(server, "_searcher", FakeSearcher())
    out = server.search_notebook("q")
    assert out[0]["text"] == "hi" and out[0]["source"] == "n.md"
