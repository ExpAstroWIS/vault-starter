# Literature search

Shared procedure for any step of a vault skill that looks for or checks
published literature (used by `ask`, `digest` and `arxiv-digest`). A
literature question is not answered from the vault alone: the vault holds only
what has been imported.

## 1. Search the vault

`mcp__notebook-kb__search_notebook` with `source_type: "paper"`, 2–4 query
variants, as in `ask` step 2. For papers that are in the vault, read the
**full-text passages** (filter with `author=`, expand with `get_neighbors`):
abstracts often omit the numbers and the discussion of causes.

## 2. Search SciX

Use the vault's SciX access (`scripts/newpaper_pkg/ads.py`; token in
`scripts/config.local`). From `scripts/`:

```python
import json, urllib.parse, urllib.request
from newpaper_pkg import ads

def search(query, rows=8, sort="citation_count desc"):
    url = ads._SEARCH + "?" + urllib.parse.urlencode({
        "q": query, "rows": rows, "sort": sort,
        "fl": "bibcode,title,first_author,year,citation_count,abstract"})
    req = urllib.request.Request(url, headers=ads._headers())
    return json.load(urllib.request.urlopen(req, timeout=40))["response"]["docs"]
```

Query technique, in the order that works:

1. **Citation-based.** Pick 2–3 anchor papers (from the vault hits, or ask the
   user for the key ones) and query
   `citations(bibcode:XXXX) abs:(term OR term)`. `references(bibcode:XXXX)`
   goes backwards. This finds far more than free text does.
2. **Short topic queries.** `abs:("phrase" term term)` with **2–4 terms**.
   Many required terms in one `abs:(...)` return nothing.
3. **Known papers.** `title:(...)` with `author:"^Surname"` and a `year:`
   range.
4. **Full abstracts** for the promising hits, by `bibcode:`. Strip the
   `<SUB>` / `<inline-formula>` markup when printing.

**An empty result is a failed query, not an empty literature.** Loosen it and
retry before concluding anything.

## 3. Report the search, up front

In the answer, before the findings:

- which sources were used: vault passages, SciX abstracts, full text;
- which topics returned nothing, so that a gap in the search is not read as a
  gap in the literature;
- that SciX-only papers were read as abstracts only, when that is the case.

Keep SciX-only findings in their own register (*SciX, not in the vault*), next to
*Your notes say* and *The paper says*; link them by SciX URL
(`https://scixplorer.org/abs/<bibcode>`), not as wikilinks.

## 4. When the question is "which model or method"

When models, libraries or methods disagree, do not treat the disagreement as a
toss-up. Search for papers that compare their predictions with observations
**before** recommending between them, without being asked.

## Privacy

Send SciX only bibliographic query terms (topics, author names, bibcodes).
Never note contents or titles of the user's own notes.
