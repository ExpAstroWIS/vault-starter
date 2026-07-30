// _projectify_tasklist.js — Projectify per-project task checklist with click-to-complete.
//
// Embed in a project note with a single dataviewjs block:
//     await dv.view("obsidian/_projectify_tasklist")
//
// Reads the host note (dv.current()) to find its project, then renders two
// sections — "Open tasks" and "Completed tasks" — each row a clickable ☐/☑.
// Clicking flips the task note's status (todo <-> done) via processFrontMatter,
// maintains the `done` tag (kept alongside `todo` so #todo/#task queries still
// match), stamps/clears a `completed` date, and bumps `modified`. Dataview
// auto-refreshes the block when the task note changes.
//
// Requires Dataview with "Enable JavaScript Queries" on. The board
// (Projectify Live Board.md) keeps an identical toggle() — edit both together.

const PRIORITY = { "1": "⏫", "2": "🔼", "3": "🔽" };

const nameOf = (pr) => {
  if (!pr) return null;
  if (Array.isArray(pr)) pr = pr[0];
  if (!pr) return null;
  return pr.path ? pr.path.split("/").pop().replace(/\.md$/, "") : String(pr);
};
const fmtDate = (d) => (d && d.toFormat) ? d.toFormat("yyyy-MM-dd") : String(d);
const ord = (t) => (t.task_order != null ? Number(t.task_order) : Infinity);
const byOrder = (a, b) =>
  (ord(a) - ord(b)) || String(a.file.name).localeCompare(String(b.file.name));

const pad = (n) => String(n).padStart(2, "0");
async function toggle(path) {
  const file = app.vault.getAbstractFileByPath(path);
  if (!file) return;
  // Surgical frontmatter edit: only touch status / the `done` tag / `completed`
  // / `modified`, leaving every other line byte-identical (so quoted
  // `created`/`modified` keep their style — unlike processFrontMatter, which
  // rewrites the whole block). `completed` is unquoted, matching `due`.
  await app.vault.process(file, (content) => {
    const m = content.match(/^(---\n)([\s\S]*?)(\n---)/);
    if (!m) return content;
    let fm = m[2];
    const d = new Date();
    const iso = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}` +
      `T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
    const today = iso.slice(0, 10);
    if (/^status:[ \t]*done[ \t]*$/m.test(fm)) {
      fm = fm.replace(/^status:.*$/m, "status: todo")
             .replace(/^[ \t]*-[ \t]*done[ \t]*\r?\n/m, "")
             .replace(/^completed:.*\r?\n?/m, "");
    } else {
      fm = fm.replace(/^status:.*$/m, "status: done");
      if (!/^[ \t]*-[ \t]*done[ \t]*$/m.test(fm))
        fm = fm.replace(/^([ \t]*)-[ \t]*todo[ \t]*$/m, `$&\n$1- done`);
      if (!/^completed:/m.test(fm))
        fm = fm.replace(/^status: done$/m, "status: done\ncompleted: " + today);
    }
    fm = fm.replace(/^(modified:[ \t]*)(["']?).*?\2[ \t]*$/m, `$1$2${iso}$2`);
    return m[1] + fm + m[3] + content.slice(m[0].length);
  });
}

const projName = dv.current().file.name;
const tasks = dv.pages("#todo or #task")
  .where((t) => (t.status === "todo" || t.status === "done") &&
                nameOf(t.project) === projName)
  .array();
const open = tasks.filter((t) => t.status !== "done").sort(byOrder);
const done = tasks.filter((t) => t.status === "done").sort(byOrder);

function renderSection(title, items, isDone) {
  dv.header(3, `${title} (${items.length})`);
  if (!items.length) {
    const e = dv.container.createDiv();
    e.style.cssText = "opacity:0.5;font-size:0.85em;font-style:italic;margin:2px 0 10px;";
    e.setText(isDone ? "nothing completed yet" : "no open tasks");
    return;
  }
  for (const t of items) {
    const row = dv.container.createDiv();
    row.style.cssText = "margin:4px 0;display:flex;align-items:baseline;gap:6px;" +
      (isDone ? "opacity:0.6;" : "");
    const box = row.createEl("span", { text: t.status === "done" ? "☑" : "☐" });
    box.style.cssText = "cursor:pointer;user-select:none;";
    box.setAttribute("aria-label", "toggle done");
    box.onclick = () => toggle(t.file.path);
    const link = row.createEl("a", {
      cls: "internal-link", text: t.file.name,
      href: t.file.name, attr: { "data-href": t.file.name },
    });
    if (isDone) link.style.textDecoration = "line-through";
    let meta = "";
    if (isDone && t.completed) meta += `  ✅ ${fmtDate(t.completed)}`;
    if (!isDone && t.due) meta += `  📅 ${fmtDate(t.due)}`;
    if (t.priority != null && PRIORITY[String(t.priority)]) {
      meta += `  ${PRIORITY[String(t.priority)]}`;
    }
    if (meta) {
      const m = row.createSpan();
      m.style.cssText = "opacity:0.85;font-size:0.85em;";
      m.setText(meta);
    }
  }
}

renderSection("Open tasks", open, false);
renderSection("Completed tasks", done, true);
