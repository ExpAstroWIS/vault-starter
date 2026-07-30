# scripts/tests/test_kb_chunk.py
from kb_pkg import chunk


def _pages(n_words_per_page):
    return [(i + 1, " ".join(f"w{i}_{j}" for j in range(n))) for i, n in enumerate(n_words_per_page)]


def test_chunk_paper_carries_page_span_and_meta():
    pages = _pages([500, 500])  # 1000 words total
    chunks = chunk.chunk_paper("Doe et al (2025) - A Study", pages, words=450, overlap=70)
    assert len(chunks) >= 2
    first = chunks[0]
    assert first.source_type == "paper"
    assert first.author == "Doe"
    assert first.title == "A Study"
    assert first.page_start == 1
    assert first.chunk_id == "Doe et al (2025) - A Study#0"
    # spans are 1-indexed page numbers within [1, 2]
    for c in chunks:
        assert 1 <= c.page_start <= c.page_end <= 2


def test_chunk_paper_overlap_repeats_words():
    pages = _pages([600])
    chunks = chunk.chunk_paper("S", pages, words=450, overlap=70)
    assert len(chunks) == 2
    tail = chunks[0].text.split()[-70:]
    head = chunks[1].text.split()[:70]
    assert tail == head


def test_chunk_note_splits_on_headings():
    text = "# Main\n\nintro\n\n## Section A\n\nalpha\n\n## Section B\n\nbeta"
    chunks = chunk.chunk_note("journal/2026-07-01.md", "journal/2026-07-01.md", text)
    sections = [c.section for c in chunks]
    assert "Main" in sections and "Section A" in sections and "Section B" in sections
    assert all(c.source_type == "note" for c in chunks)
    assert all(c.note_path == "journal/2026-07-01.md" for c in chunks)
    assert chunks[0].title == "Main"


def test_chunk_note_keeps_empty_heading_section():
    text = "# Main\n\n## Empty\n\n## Section B\n\nbeta"
    chunks = chunk.chunk_note("n.md", "n.md", text)
    sections = [c.section for c in chunks]
    assert "Empty" in sections      # heading preserved even with an empty body
    assert "Section B" in sections
    assert all(c.source_type == "note" for c in chunks)


def test_chunk_note_no_headings_single_chunk():
    chunks = chunk.chunk_note("n.md", "n.md", "just some body text with no headings")
    assert len(chunks) == 1
    assert chunks[0].section is None
