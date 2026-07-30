---
title: Example project
tags:
  - Project
  - ExampleTopic
created: "2026-01-05T09:00:00"
modified: "2026-01-05T09:00:00"
creator: Author
status: active
priority: 2
category: ideas
---

> [!info] Example note — safe to delete. /setup can remove all examples for you.

# Example project

## Goal

Show how a project note works. The `Project` tag plus a `status` (`active`,
`future`, or `done`) is what puts this card on the **Projects** board on
[[Home]]; `category` colours the card, and `priority`/`due` give the board's
sort options something to sort by. Task notes live in
`obsidian/tasks/Example project/` and point back here through their `project:`
field — see [[Read the starter guide]]. Kicked off in the [[2026-01-05]]
journal note.

You never have to write any of this by hand: capture a checklist with Home's
**🗂 Project** button and run maintenance (**🧹**), or ask Claude to
`/note2project` a todo note. The board's **＋ New project** button and each
card's **+** button create project and task notes directly.

(The 💤 badge on this card just means the note hasn't been touched in a month —
this example is dated on purpose, so it ships already looking neglected.)

## Tasks

```dataviewjs
await dv.view("obsidian/_projectify_tasklist")
```
