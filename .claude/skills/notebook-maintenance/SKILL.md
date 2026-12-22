---
name: notebook-maintenance
description: Sweep the vault for new/edited notes, route them to the right skill (newpaper for #digest paper notes, note2project for #projectify todo notes), run consistency checks, and wire notes into the link graph. Use when the user asks to run notebook maintenance, process recent notes, or do a full maintenance pass.
---

# Notebook maintenance

Survey the vault for work, present ONE consolidated plan, and execute on a single
approval. The two scan modes are **incremental** (notes changed since the last
run) and **full** (the whole vault).

**Always ask which mode first** (unless the user already said so in their
request — e.g. "full maintenance" / "the whole vault" / "just the recent notes").
Pose it as a single up-front question, then proceed to §1 with that choice:

> Run **incremental** (notes changed since the last maintenance run) or **full**
> (sweep the entire vault)? Incremental is faster and the usual default; full is
> for a periodic deep pass.

This skill orchestrates — it does not reimplement. Routing to a paper import or a
todo conversion hands off to the existing [[newpaper]] / note2project skills.

**Folder organization.** Task notes (tagged `todo`) live under
`obsidian/tasks/<Project Name>/` — one subfolder per project, named for the
project (sanitize `/ \ : | # ^ [ ]` → space or dash). A task note whose project
is unknown/unresolved goes directly in `obsidian/tasks/`. Project notes stay flat
in `obsidian/`. The board and `_projectify_tasklist` view resolve tasks by
frontmatter and Obsidian wikilinks resolve by filename, so the folder is purely
organizational — moving a note never breaks links. Keeping notes in the right
folder is a maintenance responsibility (see §4); note2project files new task
notes there.

> **Young vaults.** In a vault that has not created any projects yet,
> `obsidian/tasks/` simply does not exist and there are no task notes to
> misfile — `note2project` (or the board's own **+** buttons) creates the folder
> on first use. Treat an absent `obsidian/tasks/` as normal, not a finding.

## 1. Scan

Run the helper for the mode chosen above and read its JSON report:

- Incremental: `cd scripts && python -m maintenance_pkg`
- Full: `cd scripts && python -m maintenance_pkg --full`

The report has `in_scope` (each note with a `route`: `newpaper` | `note2project`
| `enrich` | `digest-malformed`) and `consistency` (findings of kinds
`broken-link`, `missing-*`, `unknown-category`, `done-no-completed`,
`dangling-project`, `status-tag-mismatch`, `misfiled-task`, `orphan`).

If `last_run` is null in incremental mode, say so — there was no timestamp
baseline, so only git-changed notes were detected.

Then run the **arXiv-published check** (network; sends only public bibcodes to
SciX, never note contents):

- `cd scripts && python -m maintenance_pkg.arxiv_updates`

Its JSON lists every paper whose BibTeX note is not yet final — still
**arXiv-only**, or an **advance-access record** (`tmp` in the bibcode volume
field, e.g. `2026MNRAS.tmp.1264C`, whose PDF is the unedited/early manuscript) —
each with `published_bibcode` (non-null when SciX now has a newer version:
arXiv→journal, arXiv→advance-access, or advance-access→final) and the local
PDF's annotation evidence: `pdf_annotations` (annotations embedded in the PDF
file itself) and `pdfpp_refs` (pdf++ `#page=…&selection=…` /
`&rect=…` / `&annotation=…` links to it from notes). If the helper fails
(offline, missing SciX token), report that and continue the run without this
check — never let it block the rest of maintenance.

## 2. Survey — present ONE plan, then get a single go-ahead

Summarize, grouped by route:
- **Paper imports** (`newpaper`): list each note path + its detected `identifier`.
- **Todo conversions** (`note2project`): list each note path.
- **Enrich** notes: list paths.
- **Malformed digests**: list paths (digest tag, no resolvable identifier) — these
  need the user to add an identifier; do NOT route them.
- **Consistency findings**: grouped by kind, with paths.
- **📄 arXiv→published updates:** one line per paper the §1 check flagged
  (`published_bibcode` non-null): paper, old → new bibcode, and the planned
  old-PDF disposition per §3 step 4 — *keep as `(arXiv)` / `(advance access)`
  copy (annotated; pdf++ links repointed if any)* / *delete — pending its own
  per-file prompt*. Papers still arXiv-only or in advance access with no newer
  version get a one-line count, not a listing.
- **🗓 Deadline refresh (opt-in):** add one line to the plan — "Also refresh
  deadlines (runs the **deadlines** skill)?" Default **off** in incremental
  mode; **suggest it** in a full run. Only run it if the user opts in.

Ask for one approval before any writes. If declined, stop.

## 3. Execute (after approval), in order

**0. Safety snapshot (always, before any writes).** The vault lives under
overlapping sync layers (git + Dropbox + Obsidian Sync), and this skill writes to
many notes in a burst. Uncommitted edits — including work the user is mid-way
through in Obsidian — are invisible to git and only recoverable from Dropbox /
Obsidian File Recovery if clobbered. So before the first write, snapshot any dirty
working tree so everything is git-recoverable:

```
cd the vault root
if [ -n "$(git status --porcelain)" ]; then
  git add -A && git commit -q -m "wip: pre-maintenance snapshot ($(date +%F\ %H:%M))"
fi
```

This runs *after* §1's scan (so change-detection still sees the dirty state) and is
distinct from the "do NOT auto-commit" rule in §5, which is about the maintenance
*output*. If the tree was clean, this is a no-op. Tell the user if a snapshot was
made, so they can `git reset --soft HEAD~1` to un-stage it later if they prefer.

Then, in this order (steps 1–3 per routed note, step 4 per flagged paper;
step 5 once per run):

1. **`newpaper` routes.** Invoke the **newpaper** skill with the detected
   identifier. Honor its own topic-tag confirmation gate. newpaper handles the
   ORIGINAL digest note per its own final step: **delete it** once the paper is
   imported, unless it holds more than the paper link/identifier (extra prose,
   notes, context) — in which case keep it, swap `digest` → `digested`, and link
   it to the new paper. The created paper note (with its AI-generated summary) is
   newpaper's own output.
2. **`note2project` routes.** Invoke the **note2project** skill on the note.
   Honor its plan-confirmation gate. On success, swap `projectify` → `projectified`
   in the source note's tags (note2project also adds its own `converted` tag and
   conversion callout — that is expected; the tag swap just prevents re-triggering).
3. **`enrich` routes (and the consistency fixes).** For each enrich note:
   - **Add inline `[[wikilinks]]`** where a concept, paper, person, or project is
     mentioned and a plausible target exists. Use readable concept titles, never
     CamelCase tags. Links to not-yet-created concept notes are fine. Validate
     intended targets against the report (a target already flagged `broken-link`
     that is NOT a real concept is a typo — fix it, don't add more like it).
   - **Backlinks both ways:** check whether existing notes should link TO this
     note and add those links (per CLAUDE.md "link new notes both ways").
   - Append/update a `> [!note]- Changelog` callout for significant edits; skip
     for trivial single-link tweaks. Add the AI-generated-prose callout ONLY if
     you actually write prose — adding links/metadata is not prose.
4. **arXiv/advance-access→published updates** (papers flagged by the §1 check
   and approved in the §2 plan). For each paper with a `published_bibcode`:
   - **BibTeX note:** fetch the published record —
     `cd scripts && python -c "from newpaper_pkg import ads; print(ads.export_bibtex('<published_bibcode>'))"`
     — replace the note's fenced BibTeX block with it, and update `modified`.
   - **Published PDF:** acquire it per the newpaper skill's PDF-acquisition
     rules (publisher PDF → ezproxy / real-browser fallbacks). Its target
     filename depends on the old-PDF case below. `<stem>` is the superseded
     PDF's filename without `.pdf` (PDF names keep `:`; note files use `_`).
   - **Old-PDF disposition** (the superseded arXiv preprint or advance-access
     manuscript) — decided by the helper's annotation evidence. The published
     PDF **always** ends up under the canonical `<stem>.pdf`:
     - **Annotated** (`pdf_annotations > 0` and/or `pdfpp_refs` non-empty):
       keep both — `mv` the old PDF to `<stem> (arXiv).pdf` (an arXiv
       preprint) or `<stem> (advance access).pdf` (a tmp-bibcode manuscript),
       then save the published PDF as `<stem>.pdf`. If `pdfpp_refs` is non-empty, repoint
       every pdf++ wikilink in the listed notes — target
       `<stem>.pdf#page=…` → the renamed copy's `#page=…`, embed (`![[…]]`) and
       callout forms included — so the annotations keep pointing at the exact
       copy they were made on (the display alias after `|` may keep the old
       name; that's cosmetic — update it only if trivial). Verify zero
       `[[<stem>.pdf#page=` matches remain before filing the published PDF.
       In the paper note, `[[<stem>.pdf|The paper]]` now resolves to the
       published version; add a link to the kept copy beneath it, e.g.
       `[[<stem> (arXiv).pdf|arXiv version, annotated]]`.
     - **No annotations at all:** ask the user per file — "delete the old
       (arXiv / advance-access) PDF for <paper>?" — and only on an explicit yes
       replace `papers/<stem>.pdf`
       with the published PDF. This prompt is NOT covered by the §2 blanket
       approval; never delete a PDF without it. If declined, use the keep-both
       layout above (sans repointing). (`papers/` is git-ignored — a deleted PDF
       is recoverable only via Dropbox / Obsidian File Recovery, hence the hard
       prompt.)
   - **Stale note names:** if the published year (or a changed title) no longer
     matches the `Author et al (year) - Title` filenames, report it and offer a
     rename — `git mv` both notes plus repointing every inbound `[[wikilink]]` —
     as its own approval; don't rename under the blanket go-ahead.
   - Append/update the paper note's `> [!note]- Changelog` callout (this is a
     significant edit).
5. **Deadline refresh** (only if opted in during §2). Invoke the **deadlines**
   skill; it presents its own consolidated plan and keeps its own approval
   gate, like the other sub-skills.

## 4. Consistency findings — fix safe, report the rest

- **Safe auto-fixes** (no extra confirmation): add a missing `modified` stamp
  (use the current date-time); fix an obviously broken `[[link]]` that is a clear
  typo of an existing note.
- **Task-note folder organization** (safe auto-fix): the scan helper emits a
  `misfiled-task` finding for every `todo`-tagged note not already under its
  target folder — `obsidian/tasks/<Project Name>/`, or `obsidian/tasks/` when its
  `project:` is empty/unresolved. The finding's `detail` is the target folder
  (relative to the vault root). For each, create the folder if missing and move
  the file there with `git mv` (preserves history; Obsidian links resolve by
  filename, so nothing breaks). List the moves in the report. The helper scans
  the run's notes, so incremental runs only flag in-scope (and freshly
  created/converted) task notes; a full run sweeps them all.
- **Report, do not silently change:** `unknown-category`, `dangling-project`,
  `status-tag-mismatch`, `done-no-completed`, `orphan`, and any broken link whose
  correct target is unclear. Present these for the user to decide. (Concept-stub
  dangling links are already excluded by the helper — never treat those as broken.)

## 5. Finish

- **Affected-note check (always, before reporting).** Diff the working tree
  against the §3 step-0 safety snapshot to see *every* file this run actually
  changed, and cross-check it against what the plan intended to touch:
  ```
  cd the vault root
  git diff --stat HEAD -- obsidian    # HEAD = the pre-maintenance snapshot (or last commit if the tree was clean)
  ```
  Build the **expected set** = notes you created/imported/converted/enriched +
  BibTeX/paper notes updated by the arXiv/advance-access→published step + task notes moved for
  `misfiled-task` + safe auto-fixes (missing `modified` stamps, clear typo-link
  fixes). Then **flag any note in the diff that is not in
  the expected set** — that is a note affected unexpectedly. Also flag any
  *expected* enrich note whose diff is **net-negative** (more lines removed than
  added): enrichment only adds links/callouts, so a shrinking enrich note means
  content was lost, not added. For every flagged note, show its `git diff` and ask
  the user before doing anything else — do NOT auto-revert. (If step 0 made a
  snapshot, `git reflog` / `git checkout HEAD -- <note>` recovers the pre-run
  state.) Caveat: this catches on-disk changes only — it cannot see edits lost
  from an unsaved Obsidian buffer, which is why saving before a run still matters.
- **Refresh the KB index.** If any papers or notes were added/changed this run
  (new imports, converted projects, enrich edits), refresh the local
  knowledge-base index so `notebook-kb` search stays current:
  `cd scripts && python -m kb_pkg.index`
  This is incremental — only new/changed files are re-embedded — so it's cheap
  to run even when little changed. Skip it if nothing in `papers/` or
  `obsidian/` was touched this run.
- Update the run timestamp:
  `cd scripts && python -c "from datetime import datetime; from maintenance_pkg import state; state.save_last_run(datetime.now().isoformat(timespec='seconds'))"`
  Do this even if nothing was changed, so the next incremental run has a fresh
  baseline. (For a full run that the user ran only to inspect, ask before
  stamping.)
- Report everything created/changed with paths, grouped by route.
- Do NOT auto-commit. Offer to commit in logical chunks per the vault workflow.

## Notes & conventions

- **Generated note content uses Opus** (paper summaries via newpaper, any prose).
  Enrichment wikilinking is judgment work — keep it on Opus per CLAUDE.md.
- Privacy: only public identifiers go to SciX/arXiv (newpaper and the
  arXiv-published check both send bibcodes only). Never paste note contents to
  external services.
- Preserve Hebrew/RTL and other Unicode verbatim.
- One consolidated approval up front; sub-skills keep their own gates.
