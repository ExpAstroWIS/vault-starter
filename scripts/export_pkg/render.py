"""Render a resolved markdown file into the target format — all local tools."""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

TEMPLATES = Path(__file__).parent / "templates"
PANDOC_FORMATS = ("pptx", "docx", "odt")
TEXT_FORMATS = ("email", "whatsapp")
THEMED_FORMATS = ("html", "pdf")
DOCS_CSS = TEMPLATES / "deck-theme" / "docs-light.css"
BROWSERS = ("google-chrome", "chromium", "chromium-browser")
# image sizing + link colour
DOCS_STYLE = ("<style>img{max-width:100%;height:auto;display:block;margin:8px auto;"
              "border:1px solid #DDE3EC;border-radius:6px} "
              "a{color:#0B7285;text-decoration:underline} a code{color:#0B7285}</style>")
HEBREW_RANGE = ("֐", "׿")  # Hebrew Unicode block


class RenderError(RuntimeError):
    def __init__(self, msg: str, outputs: list[Path] | None = None):
        super().__init__(msg)
        self.outputs = outputs or []  # artifacts written before the failure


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
    if fmt in THEMED_FORMATS:
        return _render_themed(md_path, fmt, outdir, stem)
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


H1_RE = re.compile(r"#\s+(.+?)\s*#*\s*$")
SUBTITLE_RE = re.compile(r"Subtitle:\s*(.+?)\s*$")
RM_RE = re.compile(r"\{\\rm\s+([^{}]*)\}")


def prepare_doc(md: str, stem: str) -> tuple[str, str, str | None]:
    """Split a draft into (body, title, subtitle) for the themed route.

    A leading `# H1` becomes the title (else the stem, de-slugged), a
    `Subtitle: ...` line right after it the subtitle; an all-italic first
    paragraph becomes a `::: lede` div; `{\\rm X}` becomes `{\\mathrm{X}}`
    (pandoc's MathML writer rejects `\\rm`).
    """
    md = RM_RE.sub(lambda m: "{\\mathrm{" + m.group(1) + "}}", md)
    lines = md.splitlines()
    nonblank = [i for i, ln in enumerate(lines) if ln.strip()]
    title, subtitle = re.sub(r"[-_]+", " ", stem).strip(), None
    if nonblank and (h1 := H1_RE.fullmatch(lines[nonblank[0]].strip())):
        title, drop = h1.group(1), [nonblank[0]]
        if len(nonblank) > 1 and (sub := SUBTITLE_RE.fullmatch(lines[nonblank[1]].strip())):
            subtitle = sub.group(1)
            drop.append(nonblank[1])
        lines = [ln for i, ln in enumerate(lines) if i not in drop]
    body = "\n".join(lines).strip("\n")
    paras = re.split(r"\n[ \t]*\n", body, maxsplit=1)
    first = paras[0].strip()
    for mk in ("*", "_"):
        if (len(first) > 2 and first[0] == first[-1] == mk
                and first[1] not in (" ", "\t") and mk not in first[1:-1]):
            paras[0] = f"::: lede\n{first[1:-1]}\n:::"
            break
    return "\n\n".join(paras) + "\n", title, subtitle


def _find_browser() -> str | None:
    for name in BROWSERS:
        if path := shutil.which(name):
            return path
    return None


def _render_themed(md_path: Path, fmt: str, outdir: Path, stem: str) -> list[Path]:
    """Light docs theme: pandoc -> standalone HTML (docs-light.css, MathML,
    no CDN) -> optionally headless-Chrome PDF."""
    body, title, subtitle = prepare_doc(md_path.read_text(encoding="utf-8"), stem)
    html = outdir / f"{stem}.html"
    body_md = outdir / f".{stem}.themed-body.md"
    body_md.write_text(body, encoding="utf-8")
    cmd = ["pandoc", str(body_md), "-f", "markdown+autolink_bare_uris",
           "-t", "html5", "--standalone", "--embed-resources", "--mathml",
           "--metadata", f"title={title}"]
    if DOCS_CSS.exists():  # optional theme; without it pandoc's default styling applies
        cmd.append(f"--css={DOCS_CSS.resolve()}")
    if subtitle:
        cmd += ["--metadata", f"subtitle={subtitle}"]
    cmd += ["-V", f"header-includes={DOCS_STYLE}", "-o", str(html)]
    try:
        _run(cmd)
    finally:
        body_md.unlink(missing_ok=True)
    if fmt == "html":
        return [html]
    pdf = outdir / f"{stem}.pdf"
    browser = _find_browser()
    if browser is None:
        raise RenderError("no headless browser found for the PDF (looked for "
                          + ", ".join(BROWSERS) + ")", outputs=[html])
    try:
        _run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
              f"--print-to-pdf={pdf.resolve()}", html.resolve().as_uri()])
    except RenderError as e:
        raise RenderError(str(e), outputs=[html]) from e
    return [html, pdf]
