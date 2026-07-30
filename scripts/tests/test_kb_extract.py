from pathlib import Path

import fitz  # pymupdf
import pytest

from kb_pkg import extract
from kb_pkg.model import Chunk


@pytest.fixture
def tiny_pdf(tmp_path) -> Path:
    doc = fitz.open()
    p1 = doc.new_page()
    p1.insert_text((72, 72), "Alpha page one about white dwarfs.")
    p2 = doc.new_page()
    p2.insert_text((72, 72), "Beta page two about double white dwarfs.")
    out = tmp_path / "Doe et al (2025) - A Study of Things.pdf"
    doc.save(out)
    doc.close()
    return out


def test_extract_pdf_returns_pages_with_numbers(tiny_pdf):
    pages = extract.extract_pdf(tiny_pdf)
    assert [n for n, _ in pages] == [1, 2]
    assert "white dwarfs" in pages[0][1]
    assert "double white dwarfs" in pages[1][1]


def test_first_author_and_title():
    stem = "Doe et al (2025) - A Study of Things"
    assert extract.first_author(stem) == "Doe"
    assert extract.paper_title(stem) == "A Study of Things"


def test_first_author_two_author_form():
    assert extract.first_author("Smith and Jones (2024) - X") == "Smith"


def test_first_author_ampersand_form():
    assert extract.first_author("Doe & Roe (2025) - X") == "Doe"


def test_first_author_bare_surname():
    assert extract.first_author("Doe (2025) - X") == "Doe"


def test_read_note(tmp_path):
    f = tmp_path / "note.md"
    f.write_text("# Title\n\nBody text.", encoding="utf-8")
    assert extract.read_note(f) == "# Title\n\nBody text."


def test_chunk_dataclass_fields():
    c = Chunk(
        chunk_id="a#0", source_id="a", source_type="paper", text="t",
        title="A", author="Doe", page_start=1, page_end=1,
        section=None, note_path=None,
    )
    assert c.chunk_id == "a#0" and c.page_start == 1
