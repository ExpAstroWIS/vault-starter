# scripts/kb_pkg/chunk.py
"""Split extracted text into embed-sized chunks with source metadata."""
import re

from .extract import first_author, paper_title
from .model import Chunk

_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")


def chunk_paper(source_id, pages, *, words=450, overlap=70):
    """Word-window chunks over concatenated pages, tracking page spans."""
    # Flatten to a list of (word, page_number).
    tagged: list[tuple[str, int]] = []
    for page_no, text in pages:
        for w in text.split():
            tagged.append((w, page_no))

    title = paper_title(source_id)
    author = first_author(source_id)
    chunks: list[Chunk] = []
    step = max(1, words - overlap)
    ordinal = 0
    for start in range(0, max(1, len(tagged)), step):
        window = tagged[start:start + words]
        if not window:
            break
        page_start = window[0][1]
        page_end = window[-1][1]
        chunks.append(Chunk(
            chunk_id=f"{source_id}#{ordinal}",
            source_id=source_id,
            source_type="paper",
            text=" ".join(w for w, _ in window),
            title=title,
            author=author,
            page_start=page_start,
            page_end=page_end,
            section=None,
            note_path=None,
        ))
        ordinal += 1
        if start + words >= len(tagged):
            break
    return chunks


def chunk_note(source_id, note_path, text):
    """One chunk per markdown heading section; whole file if no headings."""
    lines = text.splitlines()
    title = None
    sections: list[tuple[str | None, list[str]]] = []
    current_heading: str | None = None
    buf: list[str] = []

    def flush():
        has_body = any(line.strip() for line in buf)
        if current_heading is not None or has_body:
            sections.append((current_heading, buf.copy()))
        buf.clear()

    for line in lines:
        m = _HEADING.match(line)
        if m:
            flush()
            current_heading = m.group(2).strip()
            if title is None:
                title = current_heading
        else:
            buf.append(line)
    flush()

    if not sections:
        sections = [(None, lines)]

    chunks: list[Chunk] = []
    for ordinal, (heading, body) in enumerate(sections):
        body_text = "\n".join(body).strip()
        header_line = f"{heading}\n" if heading else ""
        chunks.append(Chunk(
            chunk_id=f"{source_id}#{ordinal}",
            source_id=source_id,
            source_type="note",
            text=(header_line + body_text).strip(),
            title=title,
            author=None,
            page_start=None,
            page_end=None,
            section=heading,
            note_path=note_path,
        ))
    return chunks
