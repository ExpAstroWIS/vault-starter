# scripts/tests/test_enrich_parse.py
from enrich_pkg import parse

NOTE = '''---
title: "Doe et al (2020) - A Study"
tags:
  - Papers
  - WD
  - "Koester, D."
paper_authors:
  - "Doe, J."
  - "Roe, R."
paper_year: 2020
---
![[Doe et al (2020) - A Study.pdf]]

[[Doe et al (2020) - BibTeX]]

# Abstract
We measure things. Results follow. שלום.
'''

def test_split_frontmatter_and_body():
    fm, body = parse.split(NOTE)
    assert fm.startswith("title:")
    assert body.lstrip().startswith("![[Doe")

def test_split_frontmatter_only_note_without_trailing_newline():
    """A frontmatter-only note whose closing --- has no trailing newline."""
    text = '---\ntitle: T\ncreated: "x"\nmodified: "y"\n---'
    fm, body = parse.split(text)
    assert 'created: "x"' in fm
    assert body == ""


def test_extract_fields():
    rec = parse.fields(NOTE)
    assert rec["title"] == "Doe et al (2020) - A Study"
    assert rec["paper_year"] == 2020
    assert rec["authors"] == ["Doe, J.", "Roe, R."]
    assert rec["tags"] == ["Papers", "WD", "Koester, D."]
    assert "We measure things" in rec["abstract"]
    assert "שלום" in rec["abstract"]  # RTL preserved

def test_has_summary_detects_absence_and_presence():
    assert parse.has_summary(NOTE) is False
    enriched = "> [!info]+ AI-generated summary\n> *x*\n\n" + NOTE
    assert parse.has_summary(enriched) is True
