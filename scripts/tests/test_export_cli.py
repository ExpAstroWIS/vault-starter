from pathlib import Path

import export as export_cli
from tests.test_export_citations import BIBTEX_NOTE


def _vault(tmp_path):
    papers = tmp_path / "obsidian" / "papers"
    papers.mkdir(parents=True)
    (papers / "Vance et al (2018) - BibTeX.md").write_text(BIBTEX_NOTE, encoding="utf-8")
    return tmp_path


def test_slugify():
    assert export_cli.slugify("DWD merger rates: a digest!") == "dwd-merger-rates-a-digest"


def test_email_end_to_end(tmp_path):
    vault = _vault(tmp_path)
    draft = tmp_path / "answer.md"
    draft.write_text("See [[Vance et al (2018) - The separation distribution]].",
                     encoding="utf-8")
    outdir = tmp_path / "out"
    rc = export_cli.main([str(draft), "--format", "email",
                          "--vault", str(vault), "--outdir", str(outdir)])
    assert rc == 0
    txt = (outdir / "answer.txt").read_text(encoding="utf-8")
    assert "Vance et al. 2018 (https://ui.adsabs.harvard.edu" in txt
    assert (outdir / "answer.resolved.md").exists()


def test_latex_style_writes_bib(tmp_path, monkeypatch):
    vault = _vault(tmp_path)
    draft = tmp_path / "talk.md"
    draft.write_text("[[Vance et al (2018) - X]]", encoding="utf-8")
    outdir = tmp_path / "out"
    # avoid requiring pandoc: stub the renderer
    monkeypatch.setattr(export_cli.render, "render",
                        lambda *a, **k: [outdir / "talk.tex"])
    rc = export_cli.main([str(draft), "--format", "beamer",
                          "--vault", str(vault), "--outdir", str(outdir)])
    assert rc == 0
    assert (outdir / "refs.bib").read_text(encoding="utf-8").startswith("@ARTICLE")
    assert "[@2018MNRAS_476_2584M]" in (outdir / "talk.resolved.md").read_text(encoding="utf-8")


def test_render_failure_keeps_resolved_md(tmp_path, monkeypatch):
    vault = _vault(tmp_path)
    draft = tmp_path / "x.md"
    draft.write_text("hello", encoding="utf-8")
    outdir = tmp_path / "out"

    def boom(*a, **k):
        raise export_cli.render.RenderError("tool exploded")
    monkeypatch.setattr(export_cli.render, "render", boom)
    rc = export_cli.main([str(draft), "--format", "docx",
                          "--vault", str(vault), "--outdir", str(outdir)])
    assert rc == 1
    assert (outdir / "x.resolved.md").exists()
