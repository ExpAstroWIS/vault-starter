---
name: deadlines
description: Refresh the Deadlines project's proposal/grant deadline tasks from the web — update announced dates, flag past-due tasks, and propose next-cycle rollovers. Use when the user asks to update or check deadlines, or opts in from notebook-maintenance.
---

# Deadlines refresh

Update the task notes under `obsidian/tasks/Deadlines/` from the public web.
Manual launch only — nothing here runs automatically.

> **No Deadlines project yet.** If `obsidian/tasks/Deadlines/` does not exist,
> offer to create it: a `Deadlines` project note plus one task note per deadline
> the user tracks, in the frontmatter shape of §3 (`project: "[[Deadlines]]"`).
> Then run the same refresh flow over those task notes.

## Rules

- **Privacy:** web queries contain facility/call names only (e.g. "ESO Period
  118 proposal deadline") — never vault content beyond those public names.
- **One consolidated plan → single approval → writes.** No file changes before
  the user approves. A past-due task is *flagged* with options (mark done /
  missed / roll over to next cycle) — never auto-closed.
- Preserve Hebrew/RTL text (e.g. ISF cycle names like תשפ"ח) verbatim.

## 1. Scan

Read every task note under `obsidian/tasks/Deadlines/`; skip `status: done`.
For each, collect: `title`, `due:` (may be absent), `task_order`, and any URLs
in the body (the "date TBC — check ‹URL›" pattern).

## 2. Refresh each task

1. WebFetch the URLs in the task body. If a page 404s or moved, WebSearch the
   call by its public name and use the official page instead.
2. Date announced → propose setting `due: YYYY-MM-DD` and rewriting the body's
   TBC text to "‹deadline description›: YYYY-MM-DD ‹time TZ if given›, per
   ‹URL› — checked ‹today›". Keep any other prose in the note (e.g. the HST
   note's Phase II/Phase I caveat) unless the plan says otherwise.
3. Still unannounced → propose only refreshing the checked-on date
   ("not yet published as of ‹today›").

## 3. Discover rollovers

Derive the facility set from the existing task notes (do not hardcode — read
what's there; currently ESO, HST, Gemini, ISF). For each facility whose task
has passed, or whose note says to replace it when the next call appears,
WebSearch whether the next cycle's call is announced and propose either:

- **Retitle** the existing task: rename the file with `git mv` AND update its
  `title:` field together (wikilinks resolve by filename), or
- **Create** a new task note, copying a sibling's frontmatter shape:
  `Deadlines` + `todo` tags, `status: todo`, `project: "[[Deadlines]]"`,
  `category: work`, the next free `task_order` (multiples of 10), quoted
  `created:`/`modified:` set to now, `due:` when known.

## 4. Present the plan, then write

Present ONE consolidated plan: for each task, current state → proposed change
(new due date / checked-only refresh / retitle / new note / past-due flag with
options). After approval:

- Apply the `due:` and body edits; bump `modified` (keep its quote style).
- Append/update the `> [!note]- Changelog` callout on each edited note, e.g.
  `> - ‹today› — Due date updated from ‹URL› (deadlines skill).`
- Report all changes with paths. Do NOT auto-commit; offer to commit.
