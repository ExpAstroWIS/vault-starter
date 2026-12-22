# Getting started

You've run `/setup` (if not: start a Claude Code session in the vault folder —
the Claude desktop app, or `claude` in a terminal — and type `/setup`). This
page is about the *workflow* — the handful of habits the vault is built around.

## Install the community plugins

The vault's board, paper views, and search are powered by free community
plugins. The repository ships their *settings*, not their *code* — you install
each plugin from Obsidian's built-in browser, once:

1. Open **Settings → Community plugins**. If Obsidian is in *Restricted mode*,
   click **Turn on community plugins**.
2. Click **Browse**, then search for each of these by name and click
   **Install**, then **Enable** (settings are pre-configured — no setup needed
   after installing):
   - **Dataview** — runs Home's board, agenda, and reading queue
   - **PDF++** — read and annotate paper PDFs inside Obsidian
   - **Tasks** — task tracking with due dates
   - **Minimal Theme Settings** — companion to the Minimal theme (next step)
   - **Strange New Worlds** — shows where notes reference each other
   - **Omnisearch** — better full-text search
   - **Emoji Toolbar** — quick emoji picker
3. Install the theme too: **Settings → Appearance → Themes → Manage**, search
   for **Minimal**, click **Install and use** — the dashboard's look is tuned
   for it.
4. Reload the vault (reopen it, or run *Reload app without saving* from the
   command palette) so everything picks up.

Until Dataview is installed, Home's board and stats render as empty code
blocks — that's the giveaway that this step is still pending.

## Pin Home

Open `obsidian/Home.md`, then right-click its tab and choose **Pin**. A pinned
tab stays open instead of being replaced when you click a link, so Home keeps
working as your dashboard — the status bar, the agenda, and the Projects board
are always one click away. Drag the tab to the far left too, and Home is always
the first thing you see.

## Daily and meeting notes

Dated notes live in `obsidian/journal/`, named `YYYY-MM-DD.md` (a meeting gets
a suffix: `2026-07-30 - Alice.md`). The core **Daily notes** plugin creates
and opens them — click the calendar icon in the left ribbon, or run *Daily
notes: Open today's daily note* from the command palette (Ctrl/Cmd-P). Write
meetings, ideas, and decisions there; everything else in the vault links back
to these dates.

## Papers

Each paper is a *pair* of notes in `obsidian/papers/`: a summary note
(`Author et al (2024) - Title.md`) and a matching BibTeX note. Don't create
them by hand — give Claude an identifier:

> `/newpaper` arXiv:2401.01234

It fetches the metadata and PDF, writes both notes with tags and links, and
files the PDF in `papers/` (PDFs stay on your machine — they're never
committed to git). The `Papers` Base (open `obsidian/Papers.base`) is your
library view. `/newpaper` needs the machinery layer —
[docs/SETUP-ADVANCED.md](docs/SETUP-ADVANCED.md) (or ask Claude to run it —
see [Talking to Claude](#talking-to-claude-in-the-vault)).

**Reading PDFs — the pdf++ plugin.** The paper note links to its PDF
(`[[….pdf|The paper]]`) — click the link and the PDF opens inside Obsidian. While reading,
select a passage: pdf++'s popup (or right-click) offers **copy link to
selection** — paste that into the paper note (or a journal note) and you get a
highlighted quote that links straight back to that spot in the PDF; clicking
it later reopens the paper at the right page with the selection marked. Your
highlights live in your *notes*, not in the PDF file, so the PDF stays
pristine and everything is searchable. Backlinks on the PDF's page list every
note that ever quoted it.

## Projects and tasks

Projects live on the **board** under `## Projects` on `Home` — one card per
project with its open tasks listed underneath, and a ☐ next to each task you
click to complete it. You don't build the notes by hand:

1. **Capture.** Click **🗂 Project** in Home's status bar. You get a note tagged
   `projectify` — give it a title and a plain checklist. (Any note tagged
   `projectify` with a checklist works, however you made it.)
2. **Convert.** Click **🧹** in Home's status bar, or type `/note2project` in
   Claude Code. Claude shows you the project name, category, and task list for
   approval, then writes a project note in `obsidian/` plus one task note per
   item under `obsidian/tasks/<Project name>/`.
3. **Work it.** The project shows up as a card on the board right away. Each
   card's **+** adds a task, **🔮** parks the project as *future*, **📥**
   archives it; the toolbar filters by status and category and re-sorts by
   priority or due date. **＋ New project** skips the capture step entirely.

Give a task a `due` date and it also appears in Home's **📅 Agenda** (open the
*Agenda · Recently touched* panel). Half-formed thoughts go through **➕ Inbox** —
those notes collect in the board's **Inbox** column until you file them.

Papers have the same idea for reading: the **📚 Reading queue** note, linked from
the 📚 stat in Home's status bar, lists everything you've marked `to-read` so you
can tick items off as read or skimmed.

## Capture from the web

Optional, and worth the five minutes: the official **Obsidian Web Clipper**
browser extension saves a web page straight into this vault as a note, so a
conference call, a job ad, or a blog post lands in your notebook instead of a
browser bookmark you'll never reopen.

1. Install it from [obsidian.md/clipper](https://obsidian.md/clipper) — Chrome,
   Firefox, Safari, and Edge are all supported.
2. In the extension's settings, point it at **this vault**.
3. Add the two capture templates below (extension settings → **Templates** →
   **New template**). For each: set the note location to `obsidian/`, add the
   frontmatter fields under **Properties** (using the `{{variable}}` values
   shown), and put the last line in the **Note content** box.

**Inbox clip** — your default for anything: the page's content arrives tagged
`Inbox`, so it shows up in the **Inbox** column of Home's board exactly like a
**➕ Inbox** capture, waiting to be triaged.

```markdown
---
title: "{{title}}"
tags:
  - Inbox
created: "{{date}}"
source: "{{url}}"
---
{{content}}
```

**Paper clip** — for a paper you land on (arXiv, ADS, a journal page): just the
link, tagged `digest`. On the next 🧹 maintenance run, Claude routes `digest`
notes to `/newpaper`, which imports the paper properly (PDF + notes + BibTeX) —
so clip and move on.

```markdown
---
title: "{{title}}"
tags:
  - digest
created: "{{date}}"
---
{{url}}
```

Set it up once per browser you actually clip from.

## The weekly-review habit

Once a week, type `/weekly-review`. Claude writes a dated note surveying what
changed in the last 7 days: recent notes, stale projects, due and overdue
tasks, unprocessed stubs. Five minutes of reading keeps the vault honest.

## Talking to Claude in the vault

Start a Claude Code session in the vault folder — the **Claude desktop app**
(or `claude` in a terminal; Home's buttons open one for you) — and just ask.
Some example asks and the skills they map to:

| You say | Skill |
|---|---|
| "What do my notes say about common-envelope evolution?" | `/ask` |
| "Add this paper: arXiv:2401.01234" | `/newpaper` |
| "Summarize Monday's meeting note" | `/digest` |
| "What's new on arXiv in my areas this week?" | `/arxiv-digest` |
| "Turn my 'conference todo' note into a project" | `/note2project` |
| "What changed in my vault this week?" | `/weekly-review` |
| "Which papers did I import this month?" | `/whats-new` |
| "Make a podcast episode about my common-envelope notes" | `/podcast` |

That includes the **advanced setup** itself: instead of following
[docs/SETUP-ADVANCED.md](docs/SETUP-ADVANCED.md) by hand, start a Claude Code
session in the vault folder and say:

> Set up the machinery layer for me — follow docs/SETUP-ADVANCED.md.

Claude walks the doc top to bottom — conda environments, the ADS token, the
search index — running each command and asking for your approval as it goes
(you'll need to paste in your ADS token when asked, and you can stop after any
section and pick it up again later).

Your clone is **your own git repository** — committing is how your notes get
versioned. Commit regularly; the easiest way is to ask Claude:

> commit my vault

Regular commits are also what makes pulling template updates a clean merge —
see [docs/UPDATING.md](docs/UPDATING.md).

## Conventions

Claude follows the vault's house rules — frontmatter fields, wikilinks,
labeling AI-generated text, changelog callouts — which live in
[CLAUDE.md](CLAUDE.md). Skim it once so you recognize what Claude is doing on
your behalf.
