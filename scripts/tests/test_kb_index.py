# scripts/tests/test_kb_index.py
import numpy as np

from kb_pkg import index
from kb_pkg.store import Store


class FakeEmbedder:
    dim = 3

    def embed_passages(self, texts):
        return [[float(len(t)), 1.0, 0.0] for t in texts]

    def embed_query(self, q):
        return [float(len(q)), 1.0, 0.0]


def _make_paper(papers_dir, stem, body="hello world about stars"):
    import fitz
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), body)
    doc.save(papers_dir / f"{stem}.pdf")
    doc.close()


def test_build_indexes_papers_and_notes(tmp_path):
    papers = tmp_path / "papers"; papers.mkdir()
    notes = tmp_path / "obsidian"; (notes / "sub").mkdir(parents=True)
    _make_paper(papers, "Doe et al (2025) - Stars")
    (notes / "sub" / "n.md").write_text("# Heading\n\nnote body", encoding="utf-8")
    st = Store(tmp_path / "idx")
    stats = index.build(papers, notes, st, FakeEmbedder())
    assert stats["indexed"] == 2 and stats["skipped"] == 0
    hits = st.search([20.0, 1.0, 0.0], k=10)
    assert any(h["source_type"] == "paper" for h in hits)
    assert any(h["source_type"] == "note" and h["note_path"] == "sub/n.md" for h in hits)


def test_build_is_incremental(tmp_path):
    papers = tmp_path / "papers"; papers.mkdir()
    notes = tmp_path / "obsidian"; notes.mkdir()
    _make_paper(papers, "Doe et al (2025) - Stars")
    st = Store(tmp_path / "idx")
    index.build(papers, notes, st, FakeEmbedder())
    stats = index.build(papers, notes, st, FakeEmbedder())  # nothing changed
    assert stats["indexed"] == 0 and stats["skipped"] == 1


def test_build_purges_deleted(tmp_path):
    papers = tmp_path / "papers"; papers.mkdir()
    notes = tmp_path / "obsidian"; notes.mkdir()
    _make_paper(papers, "Doe et al (2025) - Stars")
    st = Store(tmp_path / "idx")
    index.build(papers, notes, st, FakeEmbedder())
    (papers / "Doe et al (2025) - Stars.pdf").unlink()
    stats = index.build(papers, notes, st, FakeEmbedder())
    assert stats["purged"] == 1
    assert st.search([20.0, 1.0, 0.0], k=10) == []


def test_build_progress_does_not_change_results(tmp_path):
    papers = tmp_path / "papers"; papers.mkdir()
    notes = tmp_path / "obsidian"; (notes / "sub").mkdir(parents=True)
    _make_paper(papers, "Doe et al (2025) - Stars")
    (notes / "sub" / "n.md").write_text("# Heading\n\nnote body", encoding="utf-8")

    st_no_progress = Store(tmp_path / "idx_no_progress")
    stats_no_progress = index.build(papers, notes, st_no_progress, FakeEmbedder(), progress=False)

    st_progress = Store(tmp_path / "idx_progress")
    stats_progress = index.build(papers, notes, st_progress, FakeEmbedder(), progress=True)

    assert stats_no_progress == stats_progress


def test_build_default_no_stdout_noise(tmp_path, capsys):
    papers = tmp_path / "papers"; papers.mkdir()
    notes = tmp_path / "obsidian"; (notes / "sub").mkdir(parents=True)
    _make_paper(papers, "Doe et al (2025) - Stars")
    (notes / "sub" / "n.md").write_text("# Heading\n\nnote body", encoding="utf-8")
    st = Store(tmp_path / "idx")
    index.build(papers, notes, st, FakeEmbedder())
    assert capsys.readouterr().out == ""
