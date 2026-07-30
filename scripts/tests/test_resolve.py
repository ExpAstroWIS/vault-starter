from newpaper_pkg import resolve


def test_classify_bare_bibcode():
    assert resolve.classify("2015ApJ...815...63A") == ("bibcode", "2015ApJ...815...63A")

def test_classify_ads_url():
    u = "https://ui.adsabs.harvard.edu/abs/2015ApJ...815...63A/abstract"
    assert resolve.classify(u) == ("bibcode", "2015ApJ...815...63A")

def test_classify_arxiv_id():
    assert resolve.classify("2302.02611") == ("arxiv", "2302.02611")

def test_classify_arxiv_id_with_version():
    assert resolve.classify("arXiv:2302.02611v2") == ("arxiv", "2302.02611")

def test_classify_arxiv_abs_url():
    assert resolve.classify("https://arxiv.org/abs/2302.02611") == ("arxiv", "2302.02611")

def test_classify_doi_bare():
    assert resolve.classify("10.3847/1538-4365/acd53e") == ("doi", "10.3847/1538-4365/acd53e")

def test_classify_doi_url():
    assert resolve.classify("https://doi.org/10.3847/1538-4365/acd53e") == ("doi", "10.3847/1538-4365/acd53e")


from unittest.mock import patch, MagicMock


def test_to_meta_bibcode_calls_ads():
    fake = MagicMock(name="meta")
    with patch("newpaper_pkg.resolve.ads.fetch", return_value=fake) as f:
        out = resolve.to_meta("2015ApJ...815...63A")
    f.assert_called_once_with("bibcode:2015ApJ...815...63A")
    assert out is fake


def test_to_meta_arxiv_falls_back_when_ads_misses():
    fake_arxiv = MagicMock(name="arxiv_meta")
    with patch("newpaper_pkg.resolve.ads.fetch", side_effect=LookupError), \
         patch("newpaper_pkg.resolve.arxiv.fetch", return_value=fake_arxiv) as fa:
        out = resolve.to_meta("2302.02611")
    fa.assert_called_once_with("2302.02611")
    assert out is fake_arxiv


def test_disambiguation_letter(tmp_path):
    # Letters are carried by (and detected against) BibTeX notes only;
    # paper notes are disambiguated by their title text.
    (tmp_path / "papers").mkdir()
    (tmp_path / "papers" / "Doe et al (2017) - First.md").write_text("x")
    (tmp_path / "papers" / "Doe et al (2017) - BibTeX.md").write_text("x")
    (tmp_path / "papers" / "Doe et al (2018) - Other.md").write_text("x")
    with patch("newpaper_pkg.resolve.config.NOTES_DIR", tmp_path):
        assert resolve.disambiguation_letter("Doe et al (2017)") == "b"
        # a paper note without a BibTeX pair does not claim the year
        assert resolve.disambiguation_letter("Doe et al (2018)") == ""
        assert resolve.disambiguation_letter("Doe et al (2099)") == ""
    (tmp_path / "papers" / "Doe et al (2017b) - BibTeX.md").write_text("x")
    with patch("newpaper_pkg.resolve.config.NOTES_DIR", tmp_path):
        assert resolve.disambiguation_letter("Doe et al (2017)") == "c"
