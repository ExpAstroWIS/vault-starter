---
name: setup
description: One-time personalization of this starter vault — run this first. Interviews you, writes vault.config.yaml, fills CLAUDE.md and Home.md, seeds Claude's memory, and optionally removes the example notes.
---

# Vault setup

Personalize this starter vault for its new owner. Everything happens locally —
no note content, names, or answers leave this machine.

All paths below are relative to the vault root (the folder containing
`CLAUDE.md`). Work through the steps in order.

## Step 1 — Check for a previous run

If `.claude/setup-state.json` exists, setup already ran. Say so (mention the
`completed` date inside it) and ask whether to **re-run, updating the previous
answers**, before touching anything. If the user declines, stop here.

On a re-run the `{{...}}` placeholders are already gone: read the current
values from `vault.config.yaml`, ask the same interview questions with those as
defaults, then update `vault.config.yaml`, replace the *old* values where they
appear in `CLAUDE.md` / `obsidian/Home.md` / `obsidian/Papers.base` (grep for
them), and refresh the memory file — same targets as a first run, edit in place.

## Step 2 — Interview

Ask **one question at a time**; wait for each answer before the next.

1. **Name** — your name as it appears on your papers (e.g. "Jane Q. Doe").
2. **Surname** — your family name as it appears in author lists (used for
   author tags and the "My papers" view).
3. **Short display name** — a short first-person name stamped into the
   `creator:` frontmatter of notes the tooling creates. Offer their first name
   as the default.
4. **ORCID** (optional) — used by the citations skill to find your papers on
   ADS. Fine to skip.
5. **Email** (optional). Fine to skip.
6. **Institution** — e.g. "Example University".
7. **Research areas** — 3–6 short phrases (e.g. "white dwarfs",
   "exoplanet atmospheres"). These drive the arXiv digest and the Home page.
8. **Note languages** (optional) — will notes include non-English text (e.g.
   Hebrew or another RTL language)? Which languages? Fine to skip
   (English-only). Recorded in the memory file only, so Claude preserves that
   text faithfully.
9. **Launcher** — "When you click a Home button, should it open Claude Code in
   the Claude desktop app or a terminal?" The buttons on `obsidian/Home.md`
   (🧹 maintenance, 📋 weekly review, ❓ Ask) open a Claude Code session on this
   vault with the prompt already filled in — the user just presses Enter.
   **The default is the desktop app**; offer that if they have no preference.
   It needs the Claude desktop app installed to register the `claude://` scheme;
   if it isn't installed the button falls back to opening a terminal by itself,
   so the choice is a preference, not a hard requirement. Answering "terminal"
   skips the desktop attempt entirely.
10. **Machinery layer — now or later?** One-line explanation: ADS paper
    imports, exports, and semantic search need a one-time Python setup, covered
    in `docs/SETUP-ADVANCED.md`. Everything else works immediately either way.

## Step 3 — Write `vault.config.yaml`

Write `vault.config.yaml` at the vault root (it is git-ignored). It is parsed
by `scripts/personal.py`, which understands **only** flat `key: value` scalars
and inline `[a, b]` lists — no nesting, no block lists.

**Format rules (the parser is strict):**
- **Never put an inline comment after a value** — the parser keeps it as part
  of the value. Full-line `#` comments (like the header) are fine.
- Double-quote scalar values. Leave list items unquoted, and make sure no
  list item itself contains a comma (the parser splits on every comma —
  quoting does not protect it); rephrase such an area instead.
- If the user skipped ORCID or email, **omit that line entirely** (don't write
  an empty value).
- `launcher:` takes exactly `desktop` or `terminal` (unquoted is fine). Write it
  even when the user picked the default, so the file records the choice —
  `obsidian/Home.md` treats a missing key, and any other value, as `desktop`.

**Derive `topic_queries`** from the research areas: one simple ADS-style query
per area, `abs:"<area>"` (keep the double quotes inside the item; no commas
inside an item). These are the standing queries `/arxiv-digest` sends to ADS —
tell the user they can refine them in `vault.config.yaml` later (any ADS query
syntax works, e.g. narrowing an area or combining terms).

Exact template — replace the values with the interview answers, keep the keys
verbatim:

```yaml
# Per-user personalization — read by scripts/personal.py and the skills. Git-ignored.
author_name: "Jane Q. Doe"
author_surname: "Doe"
creator: "Jane"
orcid: "0000-0000-0000-0000"
email: "jane.doe@example.edu"
institution: "Example University"
research_areas: [white dwarfs, exoplanet atmospheres, supernovae]
topic_queries: [abs:"white dwarfs", abs:"exoplanet atmospheres", abs:"supernovae"]
launcher: desktop
```

## Step 4 — Fill the placeholders

Replace **every** occurrence of `{{AUTHOR_NAME}}`, `{{AUTHOR_SURNAME}}`,
`{{ORCID}}`, `{{EMAIL}}`, `{{INSTITUTION}}`, and `{{RESEARCH_AREAS}}` in
`CLAUDE.md` and `obsidian/Home.md` with the interview values:

- In **`CLAUDE.md`**, `{{RESEARCH_AREAS}}` becomes a comma-separated inline
  list ("white dwarfs, exoplanet atmospheres, supernovae").
- In **`obsidian/Home.md`**, the `- {{RESEARCH_AREAS}}` line becomes a bullet
  list, one `- area` line per research area.
- If a file doesn't contain a given placeholder, that's fine — replace
  wherever they *do* appear.

Then personalize the Papers base: in **`obsidian/Papers.base`**, the
"My papers" view filters on the literal string `"Author"`:

```yaml
- paper_authors.join(", ").contains("Author")
```

Replace `"Author"` there with the user's surname (e.g. `.contains("Doe")`),
leaving the rest of the line untouched.

**Sweep:** grep the whole vault for remaining placeholders, e.g.

```bash
grep -rnE --exclude-dir=templates --exclude-dir=.claude \
  '\{\{[A-Z_]+\}\}' . --include='*.md' --include='*.base'
```

Expect **no matches**. Notes: `templates/` is excluded because its
`{{title}}`/`{{date}}` belong to Obsidian's Templates plugin;
`.claude/` is excluded because skill instructions (including this one)
mention the placeholders by name; and the example note
`obsidian/papers/Doe et al (2020) - BibTeX.md` contains `{{Doe},` which is
ordinary BibTeX brace-nesting, not a placeholder (the uppercase-only pattern
above ignores it). Fix anything else the sweep finds before moving on.

## Step 5 — Seed Claude's memory

Create `.claude/memory/user-researcher.md` (create the directory if needed; it
is git-ignored). Exact template — fill in the interview values, and drop the
ORCID/email/languages lines if they were skipped:

```markdown
---
name: user-researcher
description: Who the user is — <name>, <institution>; research areas
metadata:
  type: user
---

The user is **<name>** (<institution>), the owner of this Obsidian research
notebook.

- **Research areas:** <comma-separated research areas>
- **Languages:** notes may include <languages> text — preserve it faithfully
- **ORCID:** <orcid>
- **Email:** <email>

Identity and research areas also live in `vault.config.yaml` (the
machine-readable copy read by scripts and skills) — keep the two in sync when
either changes.
```

Then index it in `.claude/memory/MEMORY.md`: if the file exists, append the
line; otherwise create it as:

```markdown
# Memory index

- [user-researcher](user-researcher.md) — <name>, <institution>; research areas
```

## Step 6 — Offer to remove the example notes

The vault ships five example notes so the Papers base, the Reading queue, the
Projects board, and Home's agenda have something to show. Ask whether to delete
them (recommend keeping them until the user has made a few notes of their own).
Delete **only on an explicit yes**, and only these five files:

- `obsidian/journal/2026-01-05.md`
- `obsidian/papers/Doe et al (2020) - An Example Paper.md`
- `obsidian/papers/Doe et al (2020) - BibTeX.md`
- `obsidian/Example project.md`
- `obsidian/tasks/Example project/Read the starter guide.md`

That leaves `obsidian/tasks/Example project/` empty — remove that folder too.
Keep `obsidian/tasks/` itself (it holds a `.gitkeep`; it's where every future
project's task notes go). Home's board, agenda and stats will then all render
their empty states, which is correct for a fresh vault.

## Step 7 — Environment check

Check whether the community plugins are installed: for each id in
`.obsidian/community-plugins.json`, `.obsidian/plugins/<id>/main.js` should
exist. The plugin code is *not* bundled with the repository — if any are
missing, point the user at GETTING-STARTED.md ("Install the community
plugins") and mention that Home's board and stats stay blank until **Dataview**
is installed. Then tell the user where they stand:

- **Work right now, no extra setup:** `weekly-review`, `note2project`,
  `digest`, `notebook-maintenance`, `deadlines`, `whats-new`.
- **Need the machinery layer** (`docs/SETUP-ADVANCED.md`: conda envs, ADS API
  token, KB index, Piper voices): `newpaper`, `arxiv-digest`, `citations`,
  `export`, `ask` (semantic search), `podcast` (offline speech synthesis).

If they answered "machinery now" in Step 2, point them at
`docs/SETUP-ADVANCED.md` and offer to walk through it together after setup
finishes.

## Step 8 — Record completion and suggest a commit

Write `.claude/setup-state.json`:

```json
{"completed": "<today's ISO date, e.g. 2026-07-30>"}
```

Then suggest a first git commit of the personalized vault — the changed
tracked files are `CLAUDE.md`, `obsidian/Home.md`, `obsidian/Papers.base`, and
any example-note deletions (`vault.config.yaml`, `.claude/memory/`, and
`.claude/setup-state.json` are git-ignored on purpose). For example:

```bash
git add -A && git commit -m "setup: personalize vault"
```

## Step 9 — Point at the guide

Close by pointing the user at `GETTING-STARTED.md` (vault root) for the daily
workflow: journal notes, importing papers, projects and tasks, and talking to
Claude in the vault.
