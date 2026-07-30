"""Render a resolved markdown file into the target format — all local tools."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

TEMPLATES = Path(__file__).parent / "templates"
PANDOC_FORMATS = ("pptx", "docx", "odt")
TEXT_FORMATS = ("email", "whatsapp")
HEBREW_RANGE = ("֐", "׿")  # Hebrew Unicode block


class RenderError(RuntimeError):
    pass


def _run(cmd: list[str], cwd: Path | None = None) -> None:
    try:
        proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                              timeout=300)
    except FileNotFoundError:
        raise RenderError(f"{cmd[0]} is not installed")
    except subprocess.TimeoutExpired:
        raise RenderError(f"{cmd[0]} timed out")
    if proc.returncode != 0:
        raise RenderError(f"{cmd[0]} failed:\n{proc.stderr[-2000:]}")


def _has_hebrew(text: str) -> bool:
    return any(HEBREW_RANGE[0] <= ch <= HEBREW_RANGE[1] for ch in text)


def render(md_path: Path, fmt: str, outdir: Path, stem: str,
           bib_path: Path | None = None) -> list[Path]:
    outdir.mkdir(parents=True, exist_ok=True)
    if fmt in PANDOC_FORMATS:
        out = outdir / f"{stem}.{fmt}"
        cmd = ["pandoc", str(md_path), "-o", str(out)]
        ref = TEMPLATES / f"reference.{fmt}"
        if ref.exists():
            cmd += ["--reference-doc", str(ref)]
        _run(cmd)
        if fmt == "pptx":
            _pptx_autofit(out)
        return [out]
    if fmt == "marp":
        html = outdir / f"{stem}.html"
        pdf = outdir / f"{stem}.pdf"
        base = ["npx", "-y", "@marp-team/marp-cli", str(md_path),
                "--allow-local-files", "--theme", str(TEMPLATES / "marp.css")]
        _run(base + ["-o", str(html)])
        _run(base + ["--pdf", "-o", str(pdf)])
        return [html, pdf]
    if fmt in ("beamer", "latex"):
        return _render_latex(md_path, fmt, outdir, stem, bib_path)
    if fmt in TEXT_FORMATS:
        out = outdir / f"{stem}.txt"
        shutil.copyfile(md_path, out)
        return [out]
    raise RenderError(f"unknown format: {fmt}")


def _pptx_autofit(path: Path) -> None:
    """Shrink-text-on-overflow for slide text bodies.

    Pandoc stamps an empty <a:bodyPr /> on every slide shape, which overrides
    the reference doc's normAutofit — so crowded slides run into the slide
    edge. Rewrite the slides so text shrinks to its placeholder instead.
    """
    import re
    import zipfile

    tmp = path.with_suffix(".autofit.tmp")
    with zipfile.ZipFile(path) as zin, \
            zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if re.fullmatch(r"ppt/slides/slide\d+\.xml", item.filename):
                text = data.decode("utf-8")
                text = re.sub(r"<a:bodyPr\s*/>",
                              "<a:bodyPr><a:normAutofit/></a:bodyPr>", text)
                data = text.encode("utf-8")
            zout.writestr(item, data)
    tmp.replace(path)


def _has_metropolis() -> bool:
    try:
        proc = subprocess.run(["kpsewhich", "beamerthememetropolis.sty"],
                              capture_output=True, text=True, timeout=30)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False
    return proc.returncode == 0 and bool(proc.stdout.strip())


def _render_latex(md_path: Path, fmt: str, outdir: Path, stem: str,
                  bib_path: Path | None) -> list[Path]:
    to = "beamer" if fmt == "beamer" else "latex"
    tex = outdir / f"{stem}.tex"
    pdf = outdir / f"{stem}.pdf"
    base = ["pandoc", "-s", str(md_path), "-t", to, "--pdf-engine=xelatex"]
    if to == "beamer" and _has_metropolis():
        # modern look: metropolis theme (Fira Sans) + widescreen
        base += ["-V", "theme=metropolis", "-V", "aspectratio=169"]
    if bib_path is not None and bib_path.exists():
        base += ["--citeproc", "--bibliography", str(bib_path)]
    if _has_hebrew(md_path.read_text(encoding="utf-8")):
        base += ["-V", "mainfont=DejaVu Sans"]
    _run(base + ["-o", str(tex)])
    _run(base + ["-o", str(pdf)])
    return [tex, pdf]
