from pathlib import Path
from export_pkg import citations

BIBTEX_NOTE = '''---
title: "Vance et al (2018) - BibTeX"
tags:
  - Bibtex
---
```
@ARTICLE{2018MNRAS.476.2584M,
       author = {{Vance}, Dan and {Author}, the user},
        title = "{The separation distribution and merger rate of double white dwarfs}",
         year = "2018",
          doi = {10.1093/mnras/sty339},
       eprint = {1801.04275},
       adsurl = {https://ui.adsabs.harvard.edu/abs/2018MNRAS.476.2584M},
}
```
'''


def _write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_parse_bibtex_note(tmp_path):
    p = _write(tmp_path, "Vance et al (2018) - BibTeX.md", BIBTEX_NOTE)
    cit = citations.parse_bibtex_note(p)
    assert cit.prefix == "Vance et al (2018)"
    assert cit.key == "2018MNRAS.476.2584M"
    assert cit.text == "Vance et al. 2018"
    assert cit.url == "https://ui.adsabs.harvard.edu/abs/2018MNRAS.476.2584M"
    assert cit.bibtex.startswith("@ARTICLE{2018MNRAS.476.2584M")


def test_display_text_letter_disambiguation(tmp_path):
    note = BIBTEX_NOTE.replace("Vance et al (2018)", "Vance et al (2012b)")
    p = _write(tmp_path, "Vance et al (2012b) - BibTeX.md", note)
    assert citations.parse_bibtex_note(p).text == "Vance et al. 2012b"


def test_display_text_two_authors(tmp_path):
    note = BIBTEX_NOTE.replace('"Vance et al (2018) - BibTeX"',
                               '"Badenes and Vance (2012) - BibTeX"')
    p = _write(tmp_path, "Badenes and Vance (2012) - BibTeX.md", note)
    assert citations.parse_bibtex_note(p).text == "Badenes and Vance 2012"


def test_url_fallback_arxiv_then_doi(tmp_path):
    no_ads = BIBTEX_NOTE.replace(
        "       adsurl = {https://ui.adsabs.harvard.edu/abs/2018MNRAS.476.2584M},\n", "")
    p = _write(tmp_path, "Vance et al (2018) - BibTeX.md", no_ads)
    assert citations.parse_bibtex_note(p).url == "https://arxiv.org/abs/1801.04275"
    no_arxiv = no_ads.replace("       eprint = {1801.04275},\n", "")
    p2 = _write(tmp_path, "X et al (2018) - BibTeX.md", no_arxiv)
    assert citations.parse_bibtex_note(p2).url == "https://doi.org/10.1093/mnras/sty339"


def test_parse_returns_none_without_entry(tmp_path):
    p = _write(tmp_path, "Broken (2020) - BibTeX.md", "---\ntitle: x\n---\nno code block")
    assert citations.parse_bibtex_note(p) is None


def test_write_bib_expands_journal_macro(tmp_path):
    note = BIBTEX_NOTE.replace('doi = {10.1093/mnras/sty339},',
                               'doi = {10.1093/mnras/sty339},\n'
                               '      journal = {\\mnras},')
    p = _write(tmp_path, "Vance et al (2018) - BibTeX.md", note)
    cit = citations.parse_bibtex_note(p)
    out = tmp_path / "refs.bib"
    citations.write_bib([cit], out)
    text = out.read_text(encoding="utf-8")
    assert "journal = {MNRAS}" in text
    # raw stored bibtex is untouched
    assert cit.bibtex.count("\\mnras") == 1


def test_write_bib_expands_longest_macro_first(tmp_path):
    note = BIBTEX_NOTE.replace('doi = {10.1093/mnras/sty339},',
                               'doi = {10.1093/mnras/sty339},\n'
                               '      journal = {\\apjl},')
    p = _write(tmp_path, "Vance et al (2018) - BibTeX.md", note)
    cit = citations.parse_bibtex_note(p)
    out = tmp_path / "refs.bib"
    citations.write_bib([cit], out)
    text = out.read_text(encoding="utf-8")
    assert "journal = {ApJL}" in text
    assert "{ApJ}L" not in text


def test_load_citation_map_and_write_bib(tmp_path):
    _write(tmp_path, "Vance et al (2018) - BibTeX.md", BIBTEX_NOTE)
    _write(tmp_path, "Not a bibtex note.md", "---\ntitle: x\n---\nbody")
    cmap = citations.load_citation_map(tmp_path)
    assert list(cmap) == ["Vance et al (2018)"]
    out = tmp_path / "refs.bib"
    citations.write_bib(list(cmap.values()), out)
    assert out.read_text(encoding="utf-8").startswith("@ARTICLE{2018MNRAS_476_2584M")


def test_latex_key_sanitizes_punctuation():
    assert citations.latex_key("2026ApJ..1002..207A") == "2026ApJ__1002__207A"
    assert citations.latex_key("2018MNRAS.476.2584M") == "2018MNRAS_476_2584M"


def test_write_bib_sanitizes_entry_key(tmp_path):
    note = BIBTEX_NOTE.replace("2018MNRAS.476.2584M", "2026ApJ..1002..207A")
    p = _write(tmp_path, "Adamane et al (2026) - BibTeX.md", note)
    cit = citations.parse_bibtex_note(p)
    out = tmp_path / "refs.bib"
    citations.write_bib([cit], out)
    text = out.read_text(encoding="utf-8")
    assert text.startswith("@ARTICLE{2026ApJ__1002__207A,")
    # only the key is rewritten; the adsurl keeps the raw bibcode
    assert "https://ui.adsabs.harvard.edu/abs/2026ApJ..1002..207A" in text
