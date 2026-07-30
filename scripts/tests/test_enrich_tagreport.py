# scripts/tests/test_enrich_tagreport.py
from enrich_pkg import tagreport

def test_new_tags_detected():
    before = {"WD": 300, "Binary": 150}
    after = {"WD": 305, "Binary": 150, "WideBinary": 4, "wd": 2}
    rep = tagreport.diff(before, after)
    assert "WideBinary" in rep["new"]
    assert rep["new"]["WideBinary"] == 4

def test_merge_suggestions_for_near_duplicates():
    before = {"WD": 300}
    after = {"WD": 300, "wd": 2, "WhiteDwarf": 1}
    rep = tagreport.diff(before, after)
    # case-insensitive / substring near-dupes suggested for merge into existing
    suggestions = {s["from"]: s["into"] for s in rep["merge_suggestions"]}
    assert suggestions.get("wd") == "WD"
