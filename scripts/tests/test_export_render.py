import shutil
from pathlib import Path

import pytest

from export_pkg import render

needs = lambda tool: pytest.mark.skipif(shutil.which(tool) is None,
                                        reason=f"{tool} not installed")


def _md(tmp_path, text="# Title\n\nHello *world*.\n"):
    p = tmp_path / "draft.md"
    p.write_text(text, encoding="utf-8")
    return p


def test_email_render_copies_text(tmp_path):
    md = _md(tmp_path)
    out = render.render(md, "email", tmp_path / "out", "answer")
    assert out == [tmp_path / "out" / "answer.txt"]
    assert out[0].read_text(encoding="utf-8") == md.read_text(encoding="utf-8")


def test_unknown_format_raises(tmp_path):
    with pytest.raises(render.RenderError):
        render.render(_md(tmp_path), "keynote", tmp_path / "out", "x")


def test_has_hebrew():
    assert render._has_hebrew("שלום world")
    assert not render._has_hebrew("plain ascii")


@needs("pandoc")
def test_pandoc_docx(tmp_path):
    out = render.render(_md(tmp_path), "docx", tmp_path / "out", "doc")
    assert out[0].name == "doc.docx" and out[0].stat().st_size > 0


@needs("pandoc")
def test_pandoc_pptx(tmp_path):
    md = _md(tmp_path, "# Slide one\n\n- point\n\n# Slide two\n\n- other\n")
    out = render.render(md, "pptx", tmp_path / "out", "deck")
    assert out[0].name == "deck.pptx" and out[0].stat().st_size > 0


@needs("pandoc")
@needs("xelatex")
def test_beamer_tex_and_pdf(tmp_path):
    md = _md(tmp_path, "# Frame\n\n- a bullet\n")
    out = render.render(md, "beamer", tmp_path / "out", "talk")
    assert [p.name for p in out] == ["talk.tex", "talk.pdf"]
    assert "beamer" in out[0].read_text(encoding="utf-8")[:200].lower()


@needs("pandoc")
@needs("xelatex")
def test_latex_doc_with_hebrew(tmp_path):
    md = _md(tmp_path, "# כותרת\n\nטקסט בעברית וגם English.\n")
    out = render.render(md, "latex", tmp_path / "out", "doc")
    assert "DejaVu Sans" in out[0].read_text(encoding="utf-8")
    assert out[1].suffix == ".pdf" and out[1].stat().st_size > 0


@needs("npx")
def test_marp_html(tmp_path):
    md = _md(tmp_path, "---\nmarp: true\n---\n\n# Slide\n\n---\n\n# Two\n")
    out = render.render(md, "marp", tmp_path / "out", "deck")
    assert out[0].name == "deck.html" and out[0].stat().st_size > 0
