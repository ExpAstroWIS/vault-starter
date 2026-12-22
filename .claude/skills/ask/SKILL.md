---
name: ask
description: Answer a research question FROM the vault's own notes and papers, via the notebook-kb semantic index, citing sources as [[wikilinks]]. Use when the user asks "what do my notes say about X", "ask my vault/notes/library ...", "have I written/discussed Y", "which papers in my library ...", or otherwise wants an answer grounded in this vault rather than general knowledge.
---

# Ask the vault

Answer the user's question **from the vault's contents only** — notes and paper
PDFs, via `notebook-kb` — and cite every claim as a wikilink. This is for
questions needing synthesis across sources, not a one-line `search_notebook`
lookup.

## 1. Take the question

Use the question from the invocation args; if none, ask for it.

If the question is in Hebrew, run retrieval **twice** — once in Hebrew, once in
an English translation — since the index's Hebrew embedding coverage is
unverified. Preserve any Hebrew/RTL text you quote back verbatim.

## 2. Retrieve, multi-angle

- Formulate 2–4 semantic query variants (synonyms, object designations,
  alternative phrasings) and call `mcp__notebook-kb__search_notebook` for each,
  in parallel, `k`≈8.
- Apply filters when the question implies them: `author` when a person is
  named; `source_type: "note"` when the question is about the user's own
  notes/discussions; `source_type: "paper"` when it's about the literature.
- **Complement with lexical search.** Grep `obsidian/` for exact object names
  or rare identifiers (e.g. "WD 0032-317") — short mentions in journal notes
  can score poorly semantically and the embedding search alone will miss them.

## 3. Expand and read

For each promising hit:

- If a passage looks cut off mid-argument, call `mcp__notebook-kb__get_neighbors`
  (radius 1–2) to pull surrounding context.
- If `source_id` ends in `.md`, **Read the actual note** rather than trusting
  the chunk alone — hits under `obsidian/journal/` are dated meeting/day
  context; hits under `obsidian/papers/` are paper digests.
- For PDF hits, find the paired paper note in `obsidian/papers/` by source name
  and read its summary / "relevance to my work" section instead of trusting
  the raw chunk.

- **Check for the citizen-science flag.** A paper note tagged `AICitizenScience`
  (it opens with a `[!warning] AI-driven citizen science, not peer reviewed`
  callout) is AI-driven work by a non-professional author that no referee has
  checked. When a hit comes from such a paper, PDF chunks included, look for
  the same claim in other vault sources.

## 3b. External search: only when asked

By default this skill searches **the vault only**. Search outside it (SciX, formerly ADS)
only when the user asks for it, in the question ("...and check SciX" or "ADS", "search
the literature too") or by accepting the offer of step 5. When they do, follow
[literature-search.md](literature-search.md): citation-based SciX queries first,
and report which sources were used and which topics returned nothing.

## 4. Synthesize

Write the answer directly in the conversation:

- **Cite every claim**: notes as `[[Note title]]`; PDF passages as
  `[[Paper note title]]` plus the page, e.g. `[[Author et al (2026) - Title]]
  (p.4)`. When a claim comes from a meeting/journal note, name who was there
  and when.
- **Keep three registers separate and explicit**:
  - *Your notes say* — drawn from the user's own notes/journal.
  - *The paper says* — drawn from a paper note/PDF.
  - *SciX (not in the vault)* — only when an external search was asked for
    (step 3b): papers found on SciX, linked by SciX URL, with a note when only
    the abstract was read.
  - *Background (not in the vault)* — anything from general/model knowledge.
    Label it as such; never let it blend in unlabeled with vault-grounded claims.
- **Use AI citizen-science papers with caution, and say so.** For a paper
  flagged `AICitizenScience` (step 3): never let it be the unmarked basis of a
  claim. Prefer a peer-reviewed or professional source for the same point when
  the vault has one. Where it is cited, say in the sentence itself that the
  source is AI-driven citizen science and not peer reviewed, and whether
  anything else in the vault supports the claim. Repeat the flag next to the
  paper in the Sources line.
- **End with a Sources line** — a flat list of the wikilinked notes consulted.
- **Say what was searched.** When only the vault was searched, state it
  explicitly in the answer (e.g. "Searched the vault only; nothing outside it
  was checked"), so the answer is not read as covering the literature.
- **If retrieval is thin**, say so plainly and show the best near-misses
  instead of stretching a weak match into a confident answer.

## 5. Offer follow-ups

- **Always offer an external search** when only the vault was searched: one
  line offering to search SciX for the same question. Do it only on a yes.
- Other follow-ups sparingly, only if natural — e.g. "want this saved as a
  note?" See Non-goals below for what that entails; don't do it unprompted.

## Non-goals

- **No external search unless asked.** Answer from the vault only. An SciX
  search (step 3b) runs only when the user asks for it or accepts the offer of
  step 5. No general web search.
- **No vault writes by default.** The answer lives in the conversation. Only on
  **explicit** user request, save it as a new flat note in `obsidian/`, with the
  AI-generated callout per `CLAUDE.md`:
  `> [!note] Generated by <model> on <date>.`
  Add inline `[[wikilinks]]` to concepts/papers/projects mentioned, per the
  vault's linking conventions.
- Not a substitute for a quick `search_notebook` lookup — reserve this skill for
  questions that need synthesis across multiple sources.

## Failure modes

- **KB server unreachable** — fall back to Grep-only retrieval across
  `obsidian/`, tell the user retrieval is degraded, and mention the server
  lives in `scripts/kb_pkg` (if this vault has `docs/DECISIONS.md`, see its
  2026-07-01 entry — the server is served on CPU by that decision).
- **Stale index** (a note the user knows exists doesn't show up in hits) —
  mention rebuilding it: `python -m kb_pkg.index --rebuild` (GPU auto) or
  `--device cpu` to force CPU.
- Always preserve Hebrew/RTL text verbatim in quotes and titles.

## Privacy

This vault holds unpublished personal research. Never send note/paper contents
to third-party services as part of answering — only use `notebook-kb`, Grep,
and Read against the local vault. A SciX search, when the user asks for one (step 3b), sends bibliographic
query terms only (topics, author names, bibcodes), never note contents.
