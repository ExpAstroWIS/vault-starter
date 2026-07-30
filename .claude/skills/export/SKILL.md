---
name: export
description: Export vault content or a conversation answer to a shareable format — slides (pptx / Beamer / Marp), documents (LaTeX PDF / DOCX / ODT), an email draft, or a WhatsApp message. Use when the user says "export ...", "make slides from/about ...", "turn this into a doc/PDF", "draft an email about ...", or "make a WhatsApp message from ..." (optionally with a figure from the paper attached). For synthesis-first requests ("make slides about X from my notes"), run the digest skill first, then export its output.
---

# Export

Render content into a shareable artifact. All rendering is **local**
(pandoc / xelatex / marp); never upload note content anywhere, and never
send anything — email and WhatsApp outputs are copy-paste drafts.

## 1. Determine what and which format

- **What:** the answer/digest just produced in this conversation, or one or
  more named vault notes (Read them). If the request needs vault-wide
  synthesis first ("slides about X from my notes"), run the **digest** skill
  (ephemeral is fine), then export the digest.
- **Format:** `pptx` (LibreOffice / Google Slides), `beamer`, `marp`,
  `latex` (doc PDF), `docx`, `odt`, `email`, `whatsapp`. If ambiguous
  ("slides"), ask which one.

## 2. Write the medium-adapted draft

Write a draft markdown to the session scratchpad, **keeping `[[wikilinks]]`
and `![[image embeds]]` intact** — the CLI resolves them (paper links become
author-year citations with ADS/arXiv/DOI links; `[@key]` citations + refs.bib
for beamer/latex). Alias paper links with an author-year display
(`[[Author et al (YYYY) - Title|Author et al. YYYY]]`) so any link whose
BibTeX pair is missing still degrades to readable text. Give the draft file a
descriptive stem — it names the output files and the export directory slug.

Adapt the *content* to the medium:

- **Slides (pptx/beamer/marp):** `# H1` per slide; one idea per slide,
  short bullets (≤ 2 lines each), ≤ 6 bullets/slide; a title slide; put
  caveats in `::: notes` speaker notes (pandoc) rather than on the slide.
  For **marp** only, start the draft with `---\nmarp: true\n---` frontmatter
  and separate slides with `---` lines instead of relying on H1s; marp doesn't
  support fenced divs, so use HTML comments (`<!-- ... -->`) for presenter
  notes instead of `::: notes`.
  For **beamer/latex**, write symbols in LaTeX math (`$\eta$`, `$\approx$`,
  `$10^{-12}$`) — the slide fonts lack many Unicode glyphs; and if the draft
  cites papers, end it with an empty `# References` slide so the bibliography
  gets its own frame. Beamer uses the metropolis theme (16:9) when installed.
- **Doc (latex/docx/odt):** structured prose with sections; a short
  abstract/summary paragraph up top.
- **Email:** first line `Subject: ...`, then a greeting, short prose
  paragraphs, and a sign-off with the user's name. No markdown headers.
- **WhatsApp:** short blocks, `*bold*` / `_italics_` (WhatsApp syntax),
  a few fitting emojis 🙂, plain URLs. No headers, no long paragraphs.
  A paper `[[wikilink]]` already resolves to author-year + ADS URL, so don't
  add a separate `Paper: <url>` line for the same paper.
  On request, attach a paper figure — see below.

### Paper figure attachment (WhatsApp, on request)

When the user asks to include a figure with a WhatsApp message about a paper:

1. **Locate the PDF** in `papers/` (same stem as the paper note).
2. **Choose the best-representing figure** — the key-result plot the
   abstract/conclusions hinge on, not necessarily Fig. 1. Skim the PDF
   (Read pages, or `pdftoppm -png -r 100 -f P -l P` previews) and the paper
   note's summary to decide; briefly justify the choice.
3. **Extract it unmodified** — no annotation, recoloring, resampling, or any
   other edit; cropping only *to* the figure's own boundary:
   - If `pdfimages -list` shows the figure is an embedded raster:
     `pdfimages -all -f P -l P <pdf> <out>` and use it as-is (lossless
     convert to PNG only if the native format isn't PNG/JPEG).
   - Otherwise (vector figure): render the figure region at 300 dpi with a
     PyMuPDF clip —
     `page.get_pixmap(dpi=300, clip=fitz.Rect(fractions of page.rect))` —
     then **Read the output and adjust the clip** until the whole figure
     (axis labels included, caption/running-head excluded) is captured
     cleanly. First-guess crops are usually slightly off; iterate.
4. **Save** it as `<draft-stem>-figN.png` (N = the paper's figure number):
   extract into the scratchpad, then after rendering (step 3) copy it into
   the printed export outdir (git-ignored; everything stays local — never
   upload the figure anywhere).
5. Reference it in the message text (e.g. `📊 _Fig. 2 of the paper — ..._`)
   so the recipient knows what the attached image shows.

Preserve Hebrew/RTL text faithfully. Don't include content the recipient
shouldn't see (personal journal context) unless the user asked for it.

## 3. Render

```bash
python scripts/export.py <draft.md> --format <fmt>
```

Outputs land in `exports/YYYY-MM-DD-<slug>/` (git-ignored) and are printed
one per line. On `RENDER FAILED`, read the stderr, fix the draft or tool
issue, and rerun — the resolved markdown is always kept.

## 4. Report

- List the artifact paths as clickable links.
- For **email/whatsapp**: also paste the full draft text into the
  conversation in a fenced block for easy copying.
- If a figure was attached: list the image path as a clickable link, say
  which figure was chosen and why, and remind the user to attach it manually
  (nothing is ever sent automatically).
- Offer sensible follow-ups (e.g. "open the pptx in LibreOffice?").
