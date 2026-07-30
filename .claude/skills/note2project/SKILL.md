---
name: note2project
description: Convert a textual todo note into a project with task notes, or add its items as tasks to an existing project. Use when the user points at a free-form todo/checklist note (e.g. "<topic> todo.md") and wants it turned into Projectify project + task notes.
---

# Convert a todo note into a project with tasks

The user has a free-form **todo note** (a bullet list, e.g. `startrak todo.md`,
`Obsidian todo.md`) and wants it turned into the vault's live **project + task**
notes — creating a new project or adding tasks to an existing one.

Confirm which note before starting if it is not obvious from the request.

## Target data model (the live Projectify model)

This is the model the Projectify board on [[Home]] reads. Use it — **not** the
legacy `type:`/`parent:` template in `templates/Task.md`, which the board
ignores. There is no subtask nesting: tasks are flat (no parent/child tasks)
and linked to their project via `project:`.

> **First project in a young vault.** `obsidian/tasks/` may not exist yet —
> create it (and the per-project subfolder) as part of the conversion. The
> Projects board on `Home` picks the new project up on its own.

**Folder layout.** Project notes live flat in `obsidian/`. **Task notes live
under `obsidian/tasks/<Project Name>/`** — one subfolder per project, named for
the project. A task note whose project is unknown/unresolved goes directly in
`obsidian/tasks/` (no project subfolder). The board and the `_projectify_tasklist`
view resolve tasks by frontmatter (`project:`, tags), not by location, and
Obsidian wikilinks resolve by filename — so the folder is purely organizational
and moving a note never breaks links. Sanitize the project-name folder the same
way as filenames below (replace `/ \ : | # ^ [ ]` with a space or dash).

**Project note** — tagged `Project`:

```yaml
---
title: <Project Name>
tags:
  - Project
  - <topic…>          # e.g. startrak, AMRF — the source note's topic tag(s)
created: "<YYYY-MM-DDTHH:MM:SS>"
modified: "<YYYY-MM-DDTHH:MM:SS>"
creator: <creator>    # vault.config.yaml's creator key; omit the line if unset
status: active        # active | done
category: <category>  # see vocabulary below
---
```

Body holds a `## Tasks` block that embeds the shared
`obsidian/_projectify_tasklist.js` view (copy the pattern from an existing
project note such as [[AMRF DWDs]]):

````md
## Tasks

```dataviewjs
await dv.view("obsidian/_projectify_tasklist")
```
````

The view reads the host note to find its project, then renders two sections —
**Open tasks** and **Completed tasks** — each row a clickable ☐/☑ checkbox.
Clicking flips the task note's `status` (todo↔done), maintains the `done` tag,
stamps/clears a `completed` date, and bumps `modified`; the same click-to-complete
toggle lives on the Projectify board on [[Home]]. Requires Dataview's **Enable
JavaScript Queries** setting. (The older `## Open tasks` dataview `LIST` block —
open tasks only — is superseded by this view.)

**Task note** — tagged `todo`:

```yaml
---
title: <task title>
tags:
  - <topic>           # the project's topic tag
  - todo
created: "<YYYY-MM-DDTHH:MM:SS>"
modified: "<YYYY-MM-DDTHH:MM:SS>"
creator: <creator>    # vault.config.yaml's creator key; omit the line if unset
status: todo          # todo | done
project: "[[<Project Name>]]"
category: <category>  # inherit from the project
task_order: <int>     # 10, 20, 30 … preserves the source bullet order
---
```

When a task is `done`, it also carries the `done` tag (kept alongside `todo` so
`#todo or #task` queries still match) and a `completed: <YYYY-MM-DD>` date — both
managed automatically by the checklist/board click-to-complete toggle. For a
task created already-done from a struck source bullet, add the `done` tag and set
`completed` to the conversion date.

Body = the source bullet's nested sub-bullets as an obsidian-tasks checklist
(see step 4). For a task with no sub-bullets, the body may be empty.

`category` vocabulary in use: `work`, `code ideas`, `ideas`, `group`,
`observing`, `proposals`, `reading`, `students`, `writing`. Reuse an existing
value; don't invent a new category without asking.

## Steps

1. **Read & parse the source note.** Identify each **top-level bullet** (→ one
   task) and its **nested sub-bullets** (→ the task body). Detect
   `~~strikethrough~~` = done:
   - a struck top-level bullet → a task with `status: done`;
   - a struck sub-bullet → `- [x]` in the body (un-struck → `- [ ]`).
   Preserve Hebrew/RTL and other Unicode **verbatim**. Skip pure section
   headings and empty bullets.

2. **Resolve the project.** From the source note's topic tag/title (e.g.
   `startrak`, `Obsidian`), search `obsidian/` for an existing `Project`-tagged
   note that matches (Grep `tags:` blocks for `Project` plus the topic).
   - **Found** → plan to append the tasks to it; reuse its `category`.
   - **Not found** → plan a new project note; pick a name (default: the topic,
     title-cased) and infer a `category` from the vocabulary above.

3. **Present the plan and get confirmation BEFORE writing anything.** Show:
   - the resolved existing project, or the proposed new project + its name;
   - the `category` (for confirmation/edit);
   - the full task list, each flagged **open** or **done**, with its checklist
     body.
   If the note is ambiguous — e.g. the top-level bullets are themselves
   group-headers with the real items nested under them (as in `Obsidian
   todo.md`) — say so and propose how you'll map it, rather than guessing
   silently. Let the user accept or edit.

4. **Write the notes** (only after confirmation):
   - Create the new project note (if needed) with the `## Tasks` block that
     embeds the shared `_projectify_tasklist` view (above).
   - Create one task note per top-level bullet **under `obsidian/tasks/<Project
     Name>/`** (create the folder if missing; sanitize the project name as
     above). Set `created`/`modified` to the current date-time; assign
     `task_order` in increments of 10 in source order. Title = the bullet text,
     lightly cleaned (strip the `~~`, trailing punctuation, leading verbs are
     fine to keep). The filename is the title; replace filesystem-unsafe
     characters (`/ \ : | # ^ [ ]`) with a space or dash. Body = the sub-bullet
     checklist.
   - **Dedup:** if a task with the same title already exists for that project
     (anywhere in the vault — check by `project:` + title, not just the folder),
     skip it (or merge new sub-bullets into the existing one) instead of
     creating a duplicate. If a matching task exists but sits in the wrong
     folder, move it into `obsidian/tasks/<Project Name>/`. Report what was
     skipped or moved.

5. **Mark the source note converted.** Add `converted` to its `tags:`
   frontmatter and insert a callout at the top of the body, below the
   frontmatter:
   `> [!note] Converted to [[<Project Name>]] on <YYYY-MM-DD> (Claude Opus 4.8).`
   Leave the rest of the body intact.

6. **Report** what was created/updated (project note, task notes, skipped
   duplicates) with their paths.

## Notes & conventions

- **Labeling:** task/project **bodies** are the user's own text copied verbatim,
  so they do **not** get the AI-generated-prose callout (that convention is for
  AI-written prose, not metadata or verbatim copy). The only AI marker is the
  conversion callout on the source note. Don't add a changelog callout to the
  freshly created notes.
- **Linking:** if a task or project body mentions a concept, paper, person, or
  project that has (or plausibly should have) a note, add an inline `[[wikilink]]`
  per the vault's linking conventions.
- One source note per invocation. Don't delete or archive the source note.
- This is a one-shot conversion — it does not re-sync if the source note changes
  later.
