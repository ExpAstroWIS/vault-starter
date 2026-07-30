import json
from pathlib import Path
from unittest.mock import patch, MagicMock
from newpaper_pkg import ads

FIX = Path(__file__).parent / "fixtures"


def _resp(payload, status=200):
    r = MagicMock()
    r.status_code = status
    r.json.return_value = payload
    r.raise_for_status = MagicMock()
    return r


def test_fetch_metadata_builds_papermeta():
    search = json.loads((FIX / "ads_search.json").read_text())
    export = json.loads((FIX / "ads_export.json").read_text())
    with patch("newpaper_pkg.ads.requests.get", return_value=_resp(search)), \
         patch("newpaper_pkg.ads.requests.post", return_value=_resp(export)), \
         patch("newpaper_pkg.ads.config.ads_token", return_value="tok"):
        meta = ads.fetch("bibcode:2023ApJS..267....8A")
    assert meta.bibcode == "2023ApJS..267....8A"
    assert meta.title == "Robust Data-driven Metallicities for 175 Million Stars from Gaia XP Spectra"
    assert meta.authors[0] == "Andrae, René"
    assert meta.year == 2023
    assert meta.doi == "10.3847/1538-4365/acd53e"
    assert "PUB_PDF" in meta.esources
    assert meta.bibtex.startswith("@ARTICLE")
    assert meta.bibtex_pending is False


def test_fetch_not_found_raises():
    empty = {"response": {"numFound": 0, "docs": []}}
    with patch("newpaper_pkg.ads.requests.get", return_value=_resp(empty)), \
         patch("newpaper_pkg.ads.config.ads_token", return_value="tok"):
        try:
            ads.fetch("bibcode:nope")
            assert False, "should raise"
        except LookupError:
            pass
