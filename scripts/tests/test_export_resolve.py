# scripts/tests/test_export_resolve.py
from pathlib import Path
from export_pkg import resolve
from export_pkg.citations import Citation

CIT = Citation(
    prefix="Vance et al (2018)",
    key="2018MNRAS.476.2584M",
    text="Vance et al. 2018",
    url="https://ui.adsabs.harvard.edu/abs/2018MNRAS.476.2584M",
    bibtex="@ARTICLE{2018MNRAS.476.2584M,}",
)
CMAP = {CIT.prefix: CIT}


def test_paper_link_markdown_style(tmp_path):
    md = "As shown by [[Vance et al (2018) - The separation distribution]]."
    r = resolve.flatten(md, CMAP, tmp_path, "markdown")
    assert r.text == ("As shown by [Vance et al. 2018]"
                      "(https://ui.adsabs.harvard.edu/abs/2018MNRAS.476.2584M).")
    assert r.used == [CIT]


def test_paper_link_plain_style(tmp_path):
    md = "See [[Vance et al (2018) - The separation distribution|Vance+18]]."
    r = resolve.flatten(md, CMAP, tmp_path, "plain")
    assert r.text == ("See Vance et al. 2018 "
                      "(https://ui.adsabs.harvard.edu/abs/2018MNRAS.476.2584M).")


def test_paper_link_latex_style_and_dedupe(tmp_path):
    md = "[[Vance et al (2018) - A]] and again [[Vance et al (2018) - BibTeX]]"
    r = resolve.flatten(md, CMAP, tmp_path, "latex")
    assert r.text == "[@2018MNRAS_476_2584M] and again [@2018MNRAS_476_2584M]"
    assert len(r.used) == 1


def test_nonpaper_links_flatten_to_text(tmp_path):
    md = "See [[Common envelope|CE]] and [[Double white dwarfs]]."
    r = resolve.flatten(md, {}, tmp_path, "markdown")
    assert r.text == "See CE and Double white dwarfs."
    assert r.used == []


def test_image_embed_resolves_into_images_dir(tmp_path):
    (tmp_path / "images").mkdir()
    (tmp_path / "images" / "plot.png").write_bytes(b"png")
    r = resolve.flatten("Here: ![[plot.png]]", {}, tmp_path, "markdown")
    assert r.text == f"Here: ![]({(tmp_path / 'images' / 'plot.png').as_posix()})"


def test_image_embed_percent_encodes_spaces(tmp_path):
    (tmp_path / "images").mkdir()
    (tmp_path / "images" / "my plot.png").write_bytes(b"png")
    r = resolve.flatten("![[my plot.png]]", {}, tmp_path, "markdown")
    assert "%20" in r.text
    assert " " not in r.text.split("](")[1]


def test_missing_image_and_pdf_embed(tmp_path):
    r = resolve.flatten("![[gone.png]] and ![[Vance 2018.pdf]]", {}, tmp_path, "markdown")
    assert r.text == "*(missing image: gone.png)* and *(see Vance 2018.pdf)*"


def test_note_embed_becomes_mention(tmp_path):
    r = resolve.flatten("![[Some other note]]", {}, tmp_path, "markdown")
    assert r.text == "*(see note: Some other note)*"


def test_hebrew_preserved(tmp_path):
    md = "פגישה עם [[Common envelope|מעטפת משותפת]] בנושא ננסים לבנים"
    r = resolve.flatten(md, {}, tmp_path, "markdown")
    assert r.text == "פגישה עם מעטפת משותפת בנושא ננסים לבנים"
