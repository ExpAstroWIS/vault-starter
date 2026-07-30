// _projectify_board.js — Projectify live board (toolbar + grid/masonry, live from
// note frontmatter). Embed in any note with a single dataviewjs block:
//     await dv.view("obsidian/_projectify_board")
//
// Renders into dv.container: a toolbar (status/category/sort/layout filters,
// show-done, colors, + New project) and category-coloured project columns with
// click-to-complete tasks, per-project add-task / archive / change-category.
// Requires Dataview with "Enable JavaScript Queries" on.
//
// NOTE: toggle() is duplicated in _projectify_tasklist.js — edit both together.

// Widen this note to the full window (board notes contain only the board).
// Reading view caps width on .markdown-preview-sizer; live preview caps it on
// .cm-content / .cm-line (the latter needs the CSS snippet — see _projectify_board.css).
(() => {
  let el = dv.container;
  const wide = ["markdown-preview-sizer", "cm-sizer", "cm-content"];
  while (el) {
    if (el.classList && wide.some(c => el.classList.contains(c))) {
      el.style.maxWidth = "none";
      el.style.width = "100%";
    }
    el = el.parentElement;
  }
})();

// Fallback palette for categories not in CATEGORY_COLORS (cycled by index).
const PALETTE      = ["#ffffd9","#ffd9ff","#ffebd9","#d9ffeb","#d9d9ff","#ffd9d9","#eeeeee"];
const DARK_PALETTE = ["#5c5c00","#4d0d4d","#5c2e00","#004d1f","#0d0d5c","#5c0000","#333333"];
// Curated light/dark pairs per category — distinct hues, soft pastel (light) +
// deep muted (dark); header text colour is auto-derived for contrast.
const CATEGORY_COLORS = {
  "code ideas": { light: "#a9c5f5", dark: "#1e3a6e" },  // blue
  "group":      { light: "#9ed8cd", dark: "#14534a" },  // teal
  "ideas":      { light: "#f2d27a", dark: "#6b4e12" },  // amber
  "observing":  { light: "#f7c19a", dark: "#7a3d12" },  // orange
  "proposals":  { light: "#c9b3f0", dark: "#44307a" },  // violet
  "reading":    { light: "#d8bfa0", dark: "#5c4326" },  // clay
  "students":   { light: "#a3d9ee", dark: "#134a5e" },  // cyan
  "work":       { light: "#b9c4d2", dark: "#2e3a48" },  // slate
  "writing":    { light: "#f5b3c6", dark: "#6e1f3c" },  // rose
};
const PRIORITY = { "1": "⏫", "2": "🔼", "3": "🔽" };
// Active projects with no touch (project or task `modified`, file mtime as
// fallback) within this many days get a 💤 stale badge on the card header.
const STALE_DAYS = 30;

// Projectify projects = notes the converter gave a `status` (active/done).
// Filtering on status is what distinguishes them from hand-tagged lowercase
// #project notes, which Obsidian's case-insensitive tags would otherwise match.
const allProjects = dv.pages("#Project or #SubProject").where(p => p.status);

// Stored category vocabulary: names added via the Colors… modal that may not yet
// be used by any project. `cats` is the sorted union of project-derived
// categories and this list, so a freshly-added category shows in every picker.
const EXTRA_CATS_KEY = "projectify-extra-categories";
let extraCats = [];
try {
  extraCats = JSON.parse(localStorage.getItem(EXTRA_CATS_KEY) || "[]");
  if (!Array.isArray(extraCats)) extraCats = [];
} catch (e) { extraCats = []; }
function saveExtraCats() {
  try { localStorage.setItem(EXTRA_CATS_KEY, JSON.stringify(extraCats)); } catch (e) {}
}

let cats = [];
function recomputeCats() {
  cats = [...new Set([
    ...allProjects.map(p => p.category).filter(c => c),
    ...extraCats,
  ])].sort((a, b) => String(a).toLowerCase().localeCompare(String(b).toLowerCase()));
}
recomputeCats();

// Build per-project lookups
const projCat  = {};
const projPath = {};
const projDate = {};
const projPri  = {};
const projDue  = {};
for (const p of allProjects) {
  projCat[p.file.name]  = p.category;
  projPath[p.file.name] = p.file.path;
  projDate[p.file.name] = { created: p.created, modified: p.modified, mtime: p.file.mtime };
  projPri[p.file.name]  = p.priority;
  projDue[p.file.name]  = p.due;
}
// Build status lookup (for archive/unarchive button)
const projStatus = {};
for (const p of allProjects) projStatus[p.file.name] = p.status;

// --- Category color storage ---
const COLORS_KEY = "projectify-category-colors";
let customColors = {};
try { customColors = JSON.parse(localStorage.getItem(COLORS_KEY) || "{}") || {}; } catch (e) {}
function saveColors() {
  try { localStorage.setItem(COLORS_KEY, JSON.stringify(customColors)); } catch (e) {}
}

// suggestedColor(cat): curated pair if defined, else PALETTE/DARK by cats index
function suggestedColor(cat) {
  if (cat && CATEGORY_COLORS[cat]) return CATEGORY_COLORS[cat];
  const i = cats.indexOf(cat);
  const idx = i >= 0 ? i % PALETTE.length : PALETTE.length - 1;
  return { light: PALETTE[idx], dark: DARK_PALETTE[idx] };
}

// colourFor(cat): theme-appropriate color — custom stored > suggested > #eeeeee
function colourFor(cat) {
  const theme = document.body.classList.contains("theme-dark") ? "dark" : "light";
  if (cat && customColors[cat] && customColors[cat][theme]) return customColors[cat][theme];
  if (cat && cats.includes(cat)) return suggestedColor(cat)[theme];
  return theme === "dark" ? "#333333" : "#eeeeee";
}

// textOn(hex): dark text for light backgrounds, light text for dark backgrounds
function textOn(hex) {
  const h = hex.replace("#", "");
  const r = parseInt(h.slice(0, 2), 16);
  const g = parseInt(h.slice(2, 4), 16);
  const b = parseInt(h.slice(4, 6), 16);
  return (0.299 * r + 0.587 * g + 0.114 * b) > 140 ? "#1a1a1a" : "#f5f5f5";
}

// live tasks: notes carrying a status of todo/done
const tasks = dv.pages("#todo or #task")
  .where(t => t.status === "todo" || t.status === "done");

const nameOf = (pr) => {
  if (!pr) return null;
  if (Array.isArray(pr)) pr = pr[0];
  if (!pr) return null;
  return pr.path ? pr.path.split("/").pop().replace(/\.md$/, "") : String(pr);
};
const fmtDue = (d) => (d && d.toFormat) ? d.toFormat("yyyy-MM-dd") : String(d);
const ord = (t) => (t.task_order != null ? Number(t.task_order) : Infinity);

// Click-to-complete: flip status todo<->done, keep the `done` tag alongside
// `todo`, stamp/clear an (unquoted, like `due`) `completed` date, bump
// `modified` (preserving its quote style). Surgical string edit so untouched
// frontmatter — notably quoted `created`/`modified` — keeps its formatting.
// Dataview re-renders on save. Kept identical in _projectify_tasklist.js and
// both boards — edit all together.
const pad = (n) => String(n).padStart(2, "0");
async function toggle(path) {
  const file = app.vault.getAbstractFileByPath(path);
  if (!file) return;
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

// --- Set a project's status: "active" | "future" | "done" ---
async function setProjectStatus(path, newStatus) {
  const file = app.vault.getAbstractFileByPath(path);
  if (!file) return;
  await app.vault.process(file, (content) => {
    const m = content.match(/^(---\n)([\s\S]*?)(\n---)/);
    if (!m) return content;
    let fm = m[2];
    const d = new Date();
    const iso = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}` +
      `T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
    fm = fm.replace(/^status:.*$/m, `status: ${newStatus}`);
    if (newStatus !== "done") {
      // leaving the archive: drop the `done` tag line + `completed` date if present
      fm = fm.replace(/^[ \t]*-[ \t]*done[ \t]*\r?\n/m, "")
             .replace(/^completed:.*\r?\n?/m, "");
    }
    fm = fm.replace(/^(modified:[ \t]*)(["']?).*?\2[ \t]*$/m, `$1$2${iso}$2`);
    return m[1] + fm + m[3] + content.slice(m[0].length);
  });
}

// --- Change a project's category ---
// Surgical frontmatter edit (like setProjectStatus): replace an existing
// `category:` line, else insert one after `status:`, else append. Unquoted
// scalar to match addTask and existing notes. Bumps `modified`.
async function setProjectCategory(path, cat) {
  const file = app.vault.getAbstractFileByPath(path);
  if (!file) return;
  await app.vault.process(file, (content) => {
    const m = content.match(/^(---\n)([\s\S]*?)(\n---)/);
    if (!m) return content;
    let fm = m[2];
    const d = new Date();
    const iso = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}` +
      `T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
    if (/^category:.*$/m.test(fm)) {
      fm = fm.replace(/^category:.*$/m, `category: ${cat}`);
    } else if (/^status:.*$/m.test(fm)) {
      fm = fm.replace(/^(status:.*)$/m, `$1\ncategory: ${cat}`);
    } else {
      fm = fm + `\ncategory: ${cat}`;
    }
    fm = fm.replace(/^(modified:[ \t]*)(["']?).*?\2[ \t]*$/m, `$1$2${iso}$2`);
    return m[1] + fm + m[3] + content.slice(m[0].length);
  });
}

// --- Set / clear a single frontmatter field (used for priority + due) ---
// Replace an existing `<key>:` line; else insert after `status:`; else append.
// A null/empty value removes the line entirely. Unquoted scalar. Bumps `modified`.
// `key` is only ever called with the literals "priority" | "due" | "category".
async function setProjectField(path, key, value) {
  const file = app.vault.getAbstractFileByPath(path);
  if (!file) return;
  await app.vault.process(file, (content) => {
    const m = content.match(/^(---\n)([\s\S]*?)(\n---)/);
    if (!m) return content;
    let fm = m[2];
    const d = new Date();
    const iso = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}` +
      `T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
    const lineRe = new RegExp(`^${key}:.*$`, "m");
    if (value == null || value === "") {
      fm = fm.replace(new RegExp(`^${key}:.*\\r?\\n?`, "m"), "");
    } else if (lineRe.test(fm)) {
      fm = fm.replace(lineRe, `${key}: ${value}`);
    } else if (/^status:.*$/m.test(fm)) {
      fm = fm.replace(/^(status:.*)$/m, `$1\n${key}: ${value}`);
    } else {
      fm = fm + `\n${key}: ${value}`;
    }
    fm = fm.replace(/^(modified:[ \t]*)(["']?).*?\2[ \t]*$/m, `$1$2${iso}$2`);
    return m[1] + fm + m[3] + content.slice(m[0].length);
  });
}
const setProjectPriority = (path, pri) => setProjectField(path, "priority", pri);
const setProjectDue      = (path, due) => setProjectField(path, "due", due);

const groups = {};
for (const t of tasks) {
  const g = nameOf(t.project) || "Inbox";
  (groups[g] = groups[g] || []).push(t);
}
// The Inbox column also holds captured items — notes tagged #Inbox (Projectify's
// inbox tag) — in addition to loose tasks, deduped by path.
const inboxExtra = dv.pages("#Inbox").where(p => p.file.name !== "Inbox");
const inboxSeen = new Set((groups["Inbox"] || []).map(t => t.file.path));
for (const p of inboxExtra) {
  if (!inboxSeen.has(p.file.path)) {
    (groups["Inbox"] = groups["Inbox"] || []).push(p);
    inboxSeen.add(p.file.path);
  }
}

// --- State & persistence ---
const STATE_KEY = "projectify-live-board";
const VALID_STATUS = ["active", "future", "done", "all"];
// state.categories: the string "all" (every current + future category) or an
// explicit array of selected category names.
let state = { status: "active", categories: "all", sort: "name", showDone: false, layout: "grid" };
try {
  const stored = JSON.parse(localStorage.getItem(STATE_KEY) || "null");
  if (stored) {
    state.sort     = stored.sort || "name";
    state.showDone = !!stored.showDone;
    if (Array.isArray(stored.categories)) {
      // Keep only still-existing categories; collapse to "all" when every one
      // is selected (so newly added categories show up automatically).
      const keep = stored.categories.filter(c => cats.includes(c));
      state.categories = keep.length === cats.length ? "all" : keep;
    } else if (stored.category && stored.category !== "all" && cats.includes(stored.category)) {
      state.categories = [stored.category]; // migrate the old single-select value
    } else {
      state.categories = "all";
    }
    state.status   = VALID_STATUS.includes(stored.status) ? stored.status : "active";
    state.layout   = stored.layout === "masonry" ? "masonry" : "grid";
  }
} catch (e) { /* fall back to defaults */ }

function saveState() {
  try { localStorage.setItem(STATE_KEY, JSON.stringify(state)); } catch (e) {}
}

// --- Custom DOM modal: replaces window.prompt() (unavailable in Electron) ---
function promptTitle(placeholder) {
  return new Promise((resolve) => {
    const backdrop = document.body.createDiv();
    backdrop.style.cssText = "position:fixed;inset:0;background:rgba(0,0,0,0.5);z-index:9999;display:flex;align-items:center;justify-content:center;";

    const card = backdrop.createDiv();
    card.style.cssText = "background:var(--background-primary);color:var(--text-normal);border:1px solid var(--background-modifier-border);border-radius:8px;padding:20px 24px;min-width:320px;max-width:480px;display:flex;flex-direction:column;gap:12px;box-shadow:0 8px 32px rgba(0,0,0,0.3);";

    const label = card.createEl("div");
    label.style.cssText = "font-weight:600;font-size:1em;";
    label.setText("New task title");

    const input = card.createEl("input", { type: "text" });
    input.style.cssText = "width:100%;padding:6px 8px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-secondary);color:var(--text-normal);font-size:1em;box-sizing:border-box;";
    if (placeholder) input.setAttribute("placeholder", placeholder);

    const btns = card.createDiv();
    btns.style.cssText = "display:flex;gap:8px;justify-content:flex-end;";

    const btnCancel = btns.createEl("button", { text: "Cancel" });
    btnCancel.style.cssText = "padding:5px 14px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-secondary);color:var(--text-normal);cursor:pointer;";

    const btnOk = btns.createEl("button", { text: "OK" });
    btnOk.style.cssText = "padding:5px 14px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--interactive-accent);color:var(--text-on-accent);cursor:pointer;";

    function close(val) {
      backdrop.remove();
      resolve(val);
    }

    btnOk.onclick = () => close(input.value.trim() || null);
    btnCancel.onclick = () => close(null);
    backdrop.onclick = (e) => { if (e.target === backdrop) close(null); };
    input.onkeydown = (e) => {
      if (e.key === "Enter") { e.preventDefault(); close(input.value.trim() || null); }
      if (e.key === "Escape") { e.preventDefault(); close(null); }
    };

    // Autofocus after DOM insertion
    setTimeout(() => input.focus(), 0);
  });
}

// --- Category picker modal: resolves to the chosen category string, or null on
// cancel / no change. Lists existing `cats` (current pre-selected) plus a
// free-text "New category…" field. ---
function pickCategory(current) {
  return new Promise((resolve) => {
    const backdrop = document.body.createDiv();
    backdrop.style.cssText = "position:fixed;inset:0;background:rgba(0,0,0,0.5);z-index:9999;display:flex;align-items:center;justify-content:center;";

    const card = backdrop.createDiv();
    card.style.cssText = "background:var(--background-primary);color:var(--text-normal);border:1px solid var(--background-modifier-border);border-radius:8px;padding:20px 24px;min-width:320px;max-width:480px;max-height:80vh;overflow-y:auto;display:flex;flex-direction:column;gap:10px;box-shadow:0 8px 32px rgba(0,0,0,0.3);";

    const label = card.createEl("div");
    label.style.cssText = "font-weight:600;font-size:1em;";
    label.setText("Set category");

    let chosen = current || null;
    const radios = [];

    const list = card.createDiv();
    list.style.cssText = "display:flex;flex-direction:column;gap:1px;";
    for (const c of cats) {
      const row = list.createEl("label");
      row.style.cssText = "display:flex;align-items:center;gap:8px;padding:4px 6px;cursor:pointer;border-radius:4px;";
      const rb = row.createEl("input", { type: "radio" });
      rb.name = "projectify-cat-pick";
      rb.checked = c === current;
      row.appendText(c);
      rb.onchange = () => { if (rb.checked) { chosen = c; newInput.value = ""; } };
      radios.push(rb);
    }

    // New-category row: typing selects this option
    const newRow = card.createEl("label");
    newRow.style.cssText = "display:flex;align-items:center;gap:8px;padding:4px 6px;border-top:1px solid var(--background-modifier-border);margin-top:2px;";
    const newRb = newRow.createEl("input", { type: "radio" });
    newRb.name = "projectify-cat-pick";
    const newInput = newRow.createEl("input", { type: "text" });
    newInput.setAttribute("placeholder", "New category…");
    newInput.style.cssText = "flex:1;padding:5px 8px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-secondary);color:var(--text-normal);font-size:0.9em;box-sizing:border-box;";
    newRb.onchange = () => { if (newRb.checked) { setTimeout(() => newInput.focus(), 0); } };
    newInput.oninput = () => {
      newRb.checked = true;
      radios.forEach(r => { r.checked = false; });
      chosen = newInput.value.trim() || null;
    };

    const btns = card.createDiv();
    btns.style.cssText = "display:flex;gap:8px;justify-content:flex-end;margin-top:4px;";
    const btnCancel = btns.createEl("button", { text: "Cancel" });
    btnCancel.style.cssText = "padding:5px 14px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-secondary);color:var(--text-normal);cursor:pointer;";
    const btnOk = btns.createEl("button", { text: "Save" });
    btnOk.style.cssText = "padding:5px 14px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--interactive-accent);color:var(--text-on-accent);cursor:pointer;";

    function close(val) { backdrop.remove(); resolve(val); }
    btnOk.onclick = () => {
      const typed = newInput.value.trim();
      const val = typed || chosen;
      close(val && val !== current ? val : null); // no change -> null
    };
    btnCancel.onclick = () => close(null);
    backdrop.onclick = (e) => { if (e.target === backdrop) close(null); };
  });
}

// --- Project priority/due modal → {priority, due} (each a value or null-to-clear)
// or null on cancel. curPri is a number/string or null; curDue is a Dataview date
// or string or null. ---
function pickProjectProps(curPri, curDue) {
  return new Promise((resolve) => {
    const backdrop = document.body.createDiv();
    backdrop.style.cssText = "position:fixed;inset:0;background:rgba(0,0,0,0.5);z-index:9999;display:flex;align-items:center;justify-content:center;";
    const card = backdrop.createDiv();
    card.style.cssText = "background:var(--background-primary);color:var(--text-normal);border:1px solid var(--background-modifier-border);border-radius:8px;padding:20px 24px;min-width:300px;max-width:420px;display:flex;flex-direction:column;gap:12px;box-shadow:0 8px 32px rgba(0,0,0,0.3);";
    card.createEl("div", { text: "Priority & due date" }).style.cssText = "font-weight:600;font-size:1em;";

    const priWrap = card.createDiv();
    priWrap.style.cssText = "display:flex;flex-direction:column;gap:2px;";
    priWrap.createEl("div", { text: "Priority" }).style.cssText = "font-size:0.85em;opacity:0.8;";
    let chosenPri = curPri != null ? String(curPri) : "";
    for (const [val, txt] of [["", "None"], ["1", "⏫ High"], ["2", "🔼 Medium"], ["3", "🔽 Low"]]) {
      const row = priWrap.createEl("label");
      row.style.cssText = "display:flex;align-items:center;gap:8px;padding:2px 4px;cursor:pointer;";
      const rb = row.createEl("input", { type: "radio" });
      rb.name = "projectify-proj-pri";
      rb.checked = chosenPri === val;
      row.appendText(txt);
      rb.onchange = () => { if (rb.checked) chosenPri = val; };
    }

    const dueWrap = card.createDiv();
    dueWrap.style.cssText = "display:flex;flex-direction:column;gap:2px;";
    dueWrap.createEl("div", { text: "Due date" }).style.cssText = "font-size:0.85em;opacity:0.8;";
    const dueInput = dueWrap.createEl("input", { type: "date" });
    dueInput.style.cssText = "padding:5px 8px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-secondary);color:var(--text-normal);font-size:0.9em;width:fit-content;";
    if (curDue) dueInput.value = curDue.toFormat ? curDue.toFormat("yyyy-MM-dd") : String(curDue).slice(0, 10);

    const btns = card.createDiv();
    btns.style.cssText = "display:flex;gap:8px;justify-content:flex-end;margin-top:4px;";
    const btnCancel = btns.createEl("button", { text: "Cancel" });
    btnCancel.style.cssText = "padding:5px 14px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-secondary);color:var(--text-normal);cursor:pointer;";
    const btnOk = btns.createEl("button", { text: "Save" });
    btnOk.style.cssText = "padding:5px 14px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--interactive-accent);color:var(--text-on-accent);cursor:pointer;";
    function close(val) { backdrop.remove(); resolve(val); }
    btnOk.onclick = () => close({ priority: chosenPri || null, due: dueInput.value || null });
    btnCancel.onclick = () => close(null);
    backdrop.onclick = (e) => { if (e.target === backdrop) close(null); };
  });
}

// --- Add-task handler ---
async function addTask(projectName) {
  const title = await promptTitle(`Task title for ${projectName}…`);
  if (!title) return;

  // Build local ISO timestamp
  const d = new Date();
  const iso = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}` +
    `T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;

  // Sanitize title for filename: replace / \ : | # ^ [ ] with -, collapse whitespace, trim
  const sanitize = (s) => s.replace(/[/\\:|#^[\]]/g, "-").replace(/\s+/g, " ").trim();
  const sanitized = sanitize(title);

  // Task notes live under obsidian/tasks/<Project Name>/ (same sanitize as the
  // filename). Ensure the folder chain exists before creating the note.
  const folder = `obsidian/tasks/${sanitize(projectName)}`;
  for (const dir of ["obsidian/tasks", folder]) {
    if (!app.vault.getAbstractFileByPath(dir)) {
      try { await app.vault.createFolder(dir); } catch (e) { /* already exists */ }
    }
  }

  let path = `${folder}/${sanitized}.md`;
  // Dedup if path already exists
  let suffix = 2;
  while (app.vault.getAbstractFileByPath(path)) {
    path = `${folder}/${sanitized} ${suffix}.md`;
    suffix++;
  }

  // Find topic tag: first tag on the project that isn't Project/SubProject (case-insensitive)
  const projPage = allProjects.find(p => p.file.name === projectName);
  let topicTag = null;
  if (projPage) {
    const rawTags = projPage.file.tags || projPage.tags || [];
    const tagsArr = Array.isArray(rawTags) ? rawTags : [rawTags];
    for (const t of tagsArr) {
      const tStr = String(t).replace(/^#/, "");
      if (!/^(Project|SubProject)$/i.test(tStr)) {
        topicTag = tStr;
        break;
      }
    }
  }

  // Compute task_order = max(task_order of existing tasks in project) + 10, min 10
  const projTasks = tasks.where(t => nameOf(t.project) === projectName);
  let maxOrder = 0;
  for (const t of projTasks) {
    const o = ord(t);
    if (o !== Infinity && o > maxOrder) maxOrder = o;
  }
  const taskOrder = maxOrder + 10;

  // Inherited category
  const category = projCat[projectName];

  // Build frontmatter (escape " for the YAML double-quoted title scalar)
  const yTitle = title.replace(/"/g, '\\"');
  let fm = `---\ntitle: "${yTitle}"\ntags:\n`;
  if (topicTag) fm += `  - ${topicTag}\n`;
  fm += `  - todo\ncreated: "${iso}"\nmodified: "${iso}"\ncreator: Author\nstatus: todo\nproject: "[[${projectName}]]"\ndue:\n`;
  if (category) fm += `category: ${category}\n`;
  fm += `task_order: ${taskOrder}\n---\n`;

  try {
    const file = await app.vault.create(path, fm);
    await app.workspace.getLeaf(false).openFile(file);
  } catch (err) {
    try {
      const { Notice } = require("obsidian");
      new Notice(`Could not create task note: ${err.message || err}`);
    } catch (e2) {}
  }
}

// --- New-project modal: resolves to {title, category, topicTag} or null on
// cancel. Name is required; category (existing radio or free-text new) and
// topic tag are optional. Styled like pickCategory/promptTitle. ---
function newProjectModal() {
  return new Promise((resolve) => {
    const backdrop = document.body.createDiv();
    backdrop.style.cssText = "position:fixed;inset:0;background:rgba(0,0,0,0.5);z-index:9999;display:flex;align-items:center;justify-content:center;";

    const card = backdrop.createDiv();
    card.style.cssText = "background:var(--background-primary);color:var(--text-normal);border:1px solid var(--background-modifier-border);border-radius:8px;padding:20px 24px;min-width:340px;max-width:480px;max-height:80vh;overflow-y:auto;display:flex;flex-direction:column;gap:10px;box-shadow:0 8px 32px rgba(0,0,0,0.3);";

    const heading = card.createEl("div");
    heading.style.cssText = "font-weight:600;font-size:1em;";
    heading.setText("New project");

    // Name (required)
    const nameLabel = card.createEl("div");
    nameLabel.style.cssText = "font-size:0.85em;opacity:0.8;";
    nameLabel.setText("Name");
    const nameInput = card.createEl("input", { type: "text" });
    nameInput.setAttribute("placeholder", "Project name…");
    nameInput.style.cssText = "width:100%;padding:6px 8px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-secondary);color:var(--text-normal);font-size:1em;box-sizing:border-box;";

    // Category (optional): existing radios + free-text new
    const catLabel = card.createEl("div");
    catLabel.style.cssText = "font-size:0.85em;opacity:0.8;margin-top:4px;";
    catLabel.setText("Category (optional)");
    let chosenCat = null;
    const catRadios = [];
    const catList = card.createDiv();
    catList.style.cssText = "display:flex;flex-direction:column;gap:1px;";
    for (const c of cats) {
      const row = catList.createEl("label");
      row.style.cssText = "display:flex;align-items:center;gap:8px;padding:3px 6px;cursor:pointer;border-radius:4px;";
      const rb = row.createEl("input", { type: "radio" });
      rb.name = "projectify-newproj-cat";
      row.appendText(c);
      rb.onchange = () => { if (rb.checked) { chosenCat = c; newCatInput.value = ""; } };
      catRadios.push(rb);
    }
    const newCatRow = card.createEl("label");
    newCatRow.style.cssText = "display:flex;align-items:center;gap:8px;padding:3px 6px;border-top:1px solid var(--background-modifier-border);margin-top:2px;";
    const newCatRb = newCatRow.createEl("input", { type: "radio" });
    newCatRb.name = "projectify-newproj-cat";
    const newCatInput = newCatRow.createEl("input", { type: "text" });
    newCatInput.setAttribute("placeholder", "New category…");
    newCatInput.style.cssText = "flex:1;padding:5px 8px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-secondary);color:var(--text-normal);font-size:0.9em;box-sizing:border-box;";
    newCatRb.onchange = () => { if (newCatRb.checked) setTimeout(() => newCatInput.focus(), 0); };
    newCatInput.oninput = () => {
      newCatRb.checked = true;
      catRadios.forEach(r => { r.checked = false; });
      chosenCat = newCatInput.value.trim() || null;
    };

    // Topic tag (optional)
    const tagLabel = card.createEl("div");
    tagLabel.style.cssText = "font-size:0.85em;opacity:0.8;margin-top:4px;";
    tagLabel.setText("Topic tag (optional)");
    const tagInput = card.createEl("input", { type: "text" });
    tagInput.setAttribute("placeholder", "e.g. AMRF");
    tagInput.style.cssText = "width:100%;padding:6px 8px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-secondary);color:var(--text-normal);font-size:0.9em;box-sizing:border-box;";

    // Priority (optional)
    const priLabel = card.createEl("div");
    priLabel.style.cssText = "font-size:0.85em;opacity:0.8;margin-top:4px;";
    priLabel.setText("Priority (optional)");
    const priRow = card.createDiv();
    priRow.style.cssText = "display:flex;gap:12px;flex-wrap:wrap;";
    let chosenPri = "";
    for (const [val, txt] of [["", "None"], ["1", "⏫"], ["2", "🔼"], ["3", "🔽"]]) {
      const lab = priRow.createEl("label");
      lab.style.cssText = "display:flex;align-items:center;gap:4px;cursor:pointer;font-size:0.9em;";
      const rb = lab.createEl("input", { type: "radio" });
      rb.name = "projectify-newproj-pri";
      rb.checked = val === "";
      lab.appendText(txt);
      rb.onchange = () => { if (rb.checked) chosenPri = val; };
    }

    // Due date (optional)
    const dueLabel = card.createEl("div");
    dueLabel.style.cssText = "font-size:0.85em;opacity:0.8;margin-top:4px;";
    dueLabel.setText("Due date (optional)");
    const dueInput = card.createEl("input", { type: "date" });
    dueInput.style.cssText = "padding:6px 8px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-secondary);color:var(--text-normal);font-size:0.9em;width:fit-content;";

    const btns = card.createDiv();
    btns.style.cssText = "display:flex;gap:8px;justify-content:flex-end;margin-top:4px;";
    const btnCancel = btns.createEl("button", { text: "Cancel" });
    btnCancel.style.cssText = "padding:5px 14px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-secondary);color:var(--text-normal);cursor:pointer;";
    const btnOk = btns.createEl("button", { text: "Create" });
    btnOk.style.cssText = "padding:5px 14px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--interactive-accent);color:var(--text-on-accent);cursor:pointer;";

    function close(val) { backdrop.remove(); resolve(val); }
    function submit() {
      const title = nameInput.value.trim();
      if (!title) { nameInput.focus(); return; }
      const typed = newCatInput.value.trim();
      const category = typed || chosenCat || null;
      const topicTag = tagInput.value.trim().replace(/^#/, "") || null;
      close({ title, category, topicTag, priority: chosenPri || null, due: dueInput.value || null });
    }
    btnOk.onclick = submit;
    btnCancel.onclick = () => close(null);
    backdrop.onclick = (e) => { if (e.target === backdrop) close(null); };
    nameInput.onkeydown = (e) => {
      if (e.key === "Enter") { e.preventDefault(); submit(); }
      if (e.key === "Escape") { e.preventDefault(); close(null); }
    };
    setTimeout(() => nameInput.focus(), 0);
  });
}

// --- Add-project handler ---
async function addProject() {
  const res = await newProjectModal();
  if (!res) return;
  const { title, category, topicTag, priority, due } = res;

  const d = new Date();
  const iso = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}` +
    `T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;

  // Sanitize title for filename (same rules as addTask)
  const sanitized = title.replace(/[/\\:|#^[\]]/g, "-").replace(/\s+/g, " ").trim();
  let path = `obsidian/${sanitized}.md`;
  let suffix = 2;
  while (app.vault.getAbstractFileByPath(path)) {
    path = `obsidian/${sanitized} ${suffix}.md`;
    suffix++;
  }

  // Build frontmatter (escape " for the YAML double-quoted title scalar)
  const yTitle = title.replace(/"/g, '\\"');
  let fm = `---\ntitle: "${yTitle}"\ntags:\n  - Project\n`;
  if (topicTag) fm += `  - ${topicTag}\n`;
  fm += `created: "${iso}"\nmodified: "${iso}"\ncreator: Author\nstatus: active\n`;
  if (category) fm += `category: ${category}\n`;
  if (priority) fm += `priority: ${priority}\n`;
  if (due) fm += `due: ${due}\n`;
  fm += `---\n## Tasks\n\n` + "```dataviewjs\n" + `await dv.view("obsidian/_projectify_tasklist")\n` + "```\n";

  try {
    const file = await app.vault.create(path, fm);
    await app.workspace.getLeaf(false).openFile(file);
  } catch (err) {
    try {
      const { Notice } = require("obsidian");
      new Notice(`Could not create project note: ${err.message || err}`);
    } catch (e2) {}
  }
}

// --- Toolbar ---
const toolbar = dv.container.createDiv();
toolbar.style.cssText = "display:flex;flex-wrap:wrap;align-items:center;gap:10px;padding:8px 10px;margin-bottom:10px;background:var(--background-secondary);border:1px solid var(--background-modifier-border);border-radius:6px;color:var(--text-normal);";

const selectStyle = "padding:4px 8px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-primary);color:var(--text-normal);font-size:0.9em;";

// Status filter (FIRST control)
const statusLabel = toolbar.createEl("label");
statusLabel.style.cssText = "font-size:0.9em;display:flex;align-items:center;gap:6px;";
statusLabel.appendText("Status:");
const statusSelect = statusLabel.createEl("select");
statusSelect.style.cssText = selectStyle;
const statusOpts = [
  { value: "active", text: "Active" },
  { value: "future", text: "Future" },
  { value: "done",   text: "Archived" },
  { value: "all",    text: "All" },
];
for (const o of statusOpts) {
  const opt = statusSelect.createEl("option", { text: o.text, value: o.value });
  if (state.status === o.value) opt.selected = true;
}
statusSelect.onchange = () => { state.status = statusSelect.value; saveState(); render(); };

// Category filter — multi-select dropdown with a (de)select-all toggle.
// state.categories is "all" or an explicit array of selected names.
const catWrap = toolbar.createDiv();
catWrap.style.cssText = "position:relative;font-size:0.9em;display:flex;align-items:center;gap:6px;";
catWrap.appendText("Category:");
const catBtn = catWrap.createEl("button");
catBtn.style.cssText = selectStyle + "cursor:pointer;text-align:left;min-width:120px;display:inline-flex;align-items:center;justify-content:space-between;gap:8px;";

function catLabelText() {
  if (state.categories === "all") return "All categories";
  if (state.categories.length === 0) return "None";
  if (state.categories.length === 1) return state.categories[0];
  return `${state.categories.length} of ${cats.length}`;
}
function refreshCatBtn() {
  catBtn.empty();
  catBtn.appendText(catLabelText());
  const caret = catBtn.createSpan({ text: "▾" });
  caret.style.opacity = "0.6";
}
refreshCatBtn();

let catMenu = null;
function onCatDocClick(e) {
  if (catMenu && !catMenu.contains(e.target) && !catBtn.contains(e.target)) closeCatMenu();
}
function closeCatMenu() {
  if (!catMenu) return;
  catMenu.remove();
  catMenu = null;
  document.removeEventListener("click", onCatDocClick, true);
}
// Apply a new selection: collapse to "all" when every category is checked so
// future categories show up by default. Persists and re-renders the board.
function setCategorySelection(arr) {
  state.categories = (arr.length >= cats.length) ? "all" : arr;
  saveState();
  refreshCatBtn();
  render();
}
function openCatMenu() {
  catMenu = catWrap.createDiv();
  catMenu.style.cssText = "position:absolute;top:100%;left:0;margin-top:4px;z-index:9998;background:var(--background-primary);border:1px solid var(--background-modifier-border);border-radius:6px;box-shadow:0 8px 24px rgba(0,0,0,0.3);padding:6px;min-width:170px;max-height:340px;overflow-y:auto;display:flex;flex-direction:column;gap:1px;";
  buildCatMenu();
  document.addEventListener("click", onCatDocClick, true);
}
function buildCatMenu() {
  catMenu.empty();
  const allSelected = state.categories === "all";

  // (De)select-all toggle
  const allRow = catMenu.createEl("label");
  allRow.style.cssText = "display:flex;align-items:center;gap:6px;padding:4px 6px;cursor:pointer;font-weight:600;border-bottom:1px solid var(--background-modifier-border);margin-bottom:2px;";
  const allCheck = allRow.createEl("input", { type: "checkbox" });
  allCheck.checked = allSelected;
  allRow.appendText(allSelected ? "Deselect all" : "Select all");
  allCheck.onchange = () => {
    setCategorySelection(allCheck.checked ? cats.slice() : []);
    buildCatMenu(); // rebuild rows + header to reflect the new state
  };

  for (const c of cats) {
    const row = catMenu.createEl("label");
    row.style.cssText = "display:flex;align-items:center;gap:6px;padding:3px 6px;cursor:pointer;white-space:nowrap;";
    const cb = row.createEl("input", { type: "checkbox" });
    cb.checked = state.categories === "all" || state.categories.includes(c);
    row.appendText(c);
    cb.onchange = () => {
      let arr = state.categories === "all" ? cats.slice() : state.categories.slice();
      if (cb.checked) { if (!arr.includes(c)) arr.push(c); }
      else { arr = arr.filter(x => x !== c); }
      setCategorySelection(arr);
      buildCatMenu(); // keep the header's (de)select-all state in sync
    };
  }
}
catBtn.onclick = (e) => {
  e.stopPropagation();
  if (catMenu) closeCatMenu(); else openCatMenu();
};

// Sort control
const sortLabel = toolbar.createEl("label");
sortLabel.style.cssText = "font-size:0.9em;display:flex;align-items:center;gap:6px;";
sortLabel.appendText("Sort:");
const sortSelect = sortLabel.createEl("select");
sortSelect.style.cssText = selectStyle;
const sortOpts = [
  { value: "name",     text: "Name (A→Z)" },
  { value: "priority", text: "Priority (high→low)" },
  { value: "due",      text: "Due date (soonest)" },
  { value: "created",  text: "Created (newest)" },
  { value: "modified", text: "Modified (newest)" },
];
for (const o of sortOpts) {
  const opt = sortSelect.createEl("option", { text: o.text, value: o.value });
  if (state.sort === o.value) opt.selected = true;
}
sortSelect.onchange = () => { state.sort = sortSelect.value; saveState(); render(); };

// Layout control (grid = aligned rows; masonry = projects packed at varying heights)
const layoutLabel = toolbar.createEl("label");
layoutLabel.style.cssText = "font-size:0.9em;display:flex;align-items:center;gap:6px;";
layoutLabel.appendText("Layout:");
const layoutSelect = layoutLabel.createEl("select");
layoutSelect.style.cssText = selectStyle;
const layoutOpts = [
  { value: "grid",    text: "Grid (rows)" },
  { value: "masonry", text: "Masonry (packed)" },
];
for (const o of layoutOpts) {
  const opt = layoutSelect.createEl("option", { text: o.text, value: o.value });
  if (state.layout === o.value) opt.selected = true;
}
layoutSelect.onchange = () => { state.layout = layoutSelect.value; saveState(); render(); };

// Show-done toggle
const doneLabel = toolbar.createEl("label");
doneLabel.style.cssText = "font-size:0.9em;display:flex;align-items:center;gap:6px;cursor:pointer;";
const doneCheck = doneLabel.createEl("input", { type: "checkbox" });
doneCheck.checked = state.showDone;
doneLabel.appendText("Show done tasks");
doneCheck.onchange = () => { state.showDone = doneCheck.checked; saveState(); render(); };

// Colors button
const colorsBtn = toolbar.createEl("button", { text: "Colors…" });
colorsBtn.style.cssText = "padding:4px 10px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-primary);color:var(--text-normal);font-size:0.9em;cursor:pointer;";
colorsBtn.onclick = () => openColorPicker();

// New-project button (board-level)
const newProjBtn = toolbar.createEl("button", { text: "＋ New project" });
newProjBtn.style.cssText = "padding:4px 10px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-primary);color:var(--text-normal);font-size:0.9em;cursor:pointer;";
newProjBtn.onclick = () => addProject();

// --- Pure color math (hex <-> HSL) for light/dark auto-match ---
function hexToHsl(hex) {
  const h0 = hex.replace("#", "");
  const r = parseInt(h0.slice(0, 2), 16) / 255;
  const g = parseInt(h0.slice(2, 4), 16) / 255;
  const b = parseInt(h0.slice(4, 6), 16) / 255;
  const max = Math.max(r, g, b), min = Math.min(r, g, b);
  let h = 0, s = 0; const l = (max + min) / 2;
  if (max !== min) {
    const dd = max - min;
    s = l > 0.5 ? dd / (2 - max - min) : dd / (max + min);
    if (max === r) h = (g - b) / dd + (g < b ? 6 : 0);
    else if (max === g) h = (b - r) / dd + 2;
    else h = (r - g) / dd + 4;
    h /= 6;
  }
  return { h, s, l };
}
function hslToHex(h, s, l) {
  let r, g, b;
  if (s === 0) { r = g = b = l; }
  else {
    const hue2rgb = (p, q, t) => {
      if (t < 0) t += 1;
      if (t > 1) t -= 1;
      if (t < 1 / 6) return p + (q - p) * 6 * t;
      if (t < 1 / 2) return q;
      if (t < 2 / 3) return p + (q - p) * (2 / 3 - t) * 6;
      return p;
    };
    const q = l < 0.5 ? l * (1 + s) : l + s - l * s;
    const p = 2 * l - q;
    r = hue2rgb(p, q, h + 1 / 3);
    g = hue2rgb(p, q, h);
    b = hue2rgb(p, q, h - 1 / 3);
  }
  const to = (x) => Math.round(x * 255).toString(16).padStart(2, "0");
  return `#${to(r)}${to(g)}${to(b)}`;
}
// Keep hue/saturation, retarget lightness to the opposite theme's band.
function deriveColor(hex, targetTheme) {
  const { h, s } = hexToHsl(hex);
  return hslToHex(h, s, targetTheme === "dark" ? 0.27 : 0.82);
}

// --- Reassign modal shown when removing a category still used by projects.
// Resolves {action:"reassign", to} | {action:"clear"} | null (cancel). ---
function pickReassign(cat, usingCount) {
  return new Promise((resolve) => {
    const others = cats.filter(c => c !== cat);
    const backdrop = document.body.createDiv();
    backdrop.style.cssText = "position:fixed;inset:0;background:rgba(0,0,0,0.5);z-index:10000;display:flex;align-items:center;justify-content:center;";
    const card = backdrop.createDiv();
    card.style.cssText = "background:var(--background-primary);color:var(--text-normal);border:1px solid var(--background-modifier-border);border-radius:8px;padding:20px 24px;min-width:320px;max-width:440px;max-height:80vh;overflow-y:auto;display:flex;flex-direction:column;gap:10px;box-shadow:0 8px 32px rgba(0,0,0,0.3);";
    card.createEl("div", { text: `Remove "${cat}"` }).style.cssText = "font-weight:600;font-size:1em;";
    const note = card.createEl("div");
    note.style.cssText = "font-size:0.85em;opacity:0.8;";
    note.setText(`${usingCount} project(s) use this category. Reassign them to:`);

    let chosen = { action: "clear" };
    const list = card.createDiv();
    list.style.cssText = "display:flex;flex-direction:column;gap:1px;";
    const mkRow = (labelText, val) => {
      const row = list.createEl("label");
      row.style.cssText = "display:flex;align-items:center;gap:8px;padding:4px 6px;cursor:pointer;border-radius:4px;";
      const rb = row.createEl("input", { type: "radio" });
      rb.name = "projectify-reassign";
      row.appendText(labelText);
      rb.onchange = () => { if (rb.checked) chosen = val; };
      return rb;
    };
    const clearRb = mkRow("Clear (leave uncategorized)", { action: "clear" });
    clearRb.checked = true;
    for (const o of others) mkRow(o, { action: "reassign", to: o });

    const btns = card.createDiv();
    btns.style.cssText = "display:flex;gap:8px;justify-content:flex-end;margin-top:4px;";
    const btnCancel = btns.createEl("button", { text: "Cancel" });
    btnCancel.style.cssText = "padding:5px 14px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-secondary);color:var(--text-normal);cursor:pointer;";
    const btnOk = btns.createEl("button", { text: "Remove" });
    btnOk.style.cssText = "padding:5px 14px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--interactive-accent);color:var(--text-on-accent);cursor:pointer;";
    function close(val) { backdrop.remove(); resolve(val); }
    btnOk.onclick = () => close(chosen);
    btnCancel.onclick = () => close(null);
    backdrop.onclick = (e) => { if (e.target === backdrop) close(null); };
  });
}

// --- Color picker + category editor modal ---
function openColorPicker() {
  const backdrop = document.body.createDiv();
  backdrop.style.cssText = "position:fixed;inset:0;background:rgba(0,0,0,0.5);z-index:9999;display:flex;align-items:center;justify-content:center;";

  const card = backdrop.createDiv();
  card.style.cssText = "background:var(--background-primary);color:var(--text-normal);border:1px solid var(--background-modifier-border);border-radius:8px;padding:20px 24px;min-width:380px;max-width:560px;max-height:80vh;overflow-y:auto;display:flex;flex-direction:column;gap:12px;box-shadow:0 8px 32px rgba(0,0,0,0.3);";

  card.createEl("div", { text: "Category colors" }).style.cssText = "font-weight:600;font-size:1em;";

  // Auto-match toggle (session-only; not persisted)
  let autoMatch = false;
  const amLabel = card.createEl("label");
  amLabel.style.cssText = "display:flex;align-items:center;gap:6px;font-size:0.85em;cursor:pointer;";
  const amCheck = amLabel.createEl("input", { type: "checkbox" });
  amLabel.appendText("Auto-match dark ↔ light (edit one, derive the other)");
  amCheck.onchange = () => { autoMatch = amCheck.checked; };

  // Staged swatch values, keyed by category (survives row rebuilds).
  const working = {};
  function seedWorking() {
    for (const cat of cats) {
      if (working[cat]) continue;
      const stored = customColors[cat] || {};
      const sug = suggestedColor(cat);
      working[cat] = { light: stored.light || sug.light, dark: stored.dark || sug.dark };
    }
  }
  seedWorking();

  const listWrap = card.createDiv();
  listWrap.style.cssText = "display:flex;flex-direction:column;gap:8px;";

  function renderRows() {
    listWrap.empty();
    for (const cat of cats) {
      const row = listWrap.createDiv();
      row.style.cssText = "display:flex;align-items:center;gap:8px;font-size:0.9em;";

      // Editable name (commit on blur / Enter)
      const nameInput = row.createEl("input", { type: "text" });
      nameInput.value = cat;
      nameInput.style.cssText = "flex:1;min-width:0;padding:3px 6px;border:1px solid transparent;border-radius:4px;background:transparent;color:var(--text-normal);font-size:0.9em;";
      nameInput.onfocus = () => { nameInput.style.border = "1px solid var(--background-modifier-border)"; nameInput.style.background = "var(--background-secondary)"; };
      const commitRename = async () => {
        nameInput.style.border = "1px solid transparent";
        nameInput.style.background = "transparent";
        const next = nameInput.value.trim();
        if (!next || next === cat) { nameInput.value = cat; return; }
        if (cats.some(c => c !== cat && c.toLowerCase() === next.toLowerCase())) { nameInput.value = cat; return; }
        // rewrite category: in every using-project note
        for (const p of allProjects.where(p => p.category === cat)) {
          try { await setProjectCategory(p.file.path, next); } catch (e) { try { const { Notice } = require("obsidian"); new Notice(`Could not update project: ${e.message || e}`); } catch (e2) {} }
        }
        // migrate stored color + extra-list entry
        if (customColors[cat]) { customColors[next] = customColors[cat]; delete customColors[cat]; saveColors(); }
        if (working[cat]) { working[next] = working[cat]; delete working[cat]; }
        const ei = extraCats.indexOf(cat);
        if (ei >= 0) { extraCats[ei] = next; saveExtraCats(); }
        recomputeCats();
        renderRows();
        render();
      };
      nameInput.onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); nameInput.blur(); } };
      nameInput.onblur = commitRename;

      // Light / dark swatches
      const lightLabel = row.createEl("label");
      lightLabel.style.cssText = "display:flex;align-items:center;gap:3px;font-size:0.8em;";
      lightLabel.appendText("☀");
      const lightInput = lightLabel.createEl("input", { type: "color" });
      lightInput.value = working[cat].light;

      const darkLabel = row.createEl("label");
      darkLabel.style.cssText = "display:flex;align-items:center;gap:3px;font-size:0.8em;";
      darkLabel.appendText("🌙");
      const darkInput = darkLabel.createEl("input", { type: "color" });
      darkInput.value = working[cat].dark;

      lightInput.oninput = () => {
        working[cat].light = lightInput.value;
        if (autoMatch) { working[cat].dark = deriveColor(lightInput.value, "dark"); darkInput.value = working[cat].dark; }
      };
      darkInput.oninput = () => {
        working[cat].dark = darkInput.value;
        if (autoMatch) { working[cat].light = deriveColor(darkInput.value, "light"); lightInput.value = working[cat].light; }
      };

      const resetBtn = row.createEl("button", { text: "Reset" });
      resetBtn.style.cssText = "padding:2px 8px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-secondary);color:var(--text-normal);font-size:0.8em;cursor:pointer;flex-shrink:0;";
      resetBtn.onclick = () => {
        const sug = suggestedColor(cat);
        working[cat] = { light: sug.light, dark: sug.dark };
        lightInput.value = sug.light;
        darkInput.value = sug.dark;
      };

      const rmBtn = row.createEl("button", { text: "🗑" });
      rmBtn.style.cssText = "padding:2px 8px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-secondary);color:var(--text-normal);font-size:0.8em;cursor:pointer;flex-shrink:0;";
      rmBtn.setAttribute("aria-label", `Remove category ${cat}`);
      rmBtn.onclick = async () => {
        const users = allProjects.where(p => p.category === cat).array();
        if (users.length > 0) {
          const res = await pickReassign(cat, users.length);
          if (!res) return;
          for (const p of users) {
            try {
              if (res.action === "reassign") await setProjectCategory(p.file.path, res.to);
              else await setProjectField(p.file.path, "category", null);
            } catch (e) { try { const { Notice } = require("obsidian"); new Notice(`Could not update project: ${e.message || e}`); } catch (e2) {} }
          }
        }
        if (customColors[cat]) { delete customColors[cat]; saveColors(); }
        delete working[cat];
        const ei = extraCats.indexOf(cat);
        if (ei >= 0) { extraCats.splice(ei, 1); saveExtraCats(); }
        recomputeCats();
        renderRows();
        render();
      };
    }
  }
  renderRows();

  // Add-category field
  const addWrap = card.createDiv();
  addWrap.style.cssText = "display:flex;gap:8px;align-items:center;border-top:1px solid var(--background-modifier-border);padding-top:10px;";
  const addInput = addWrap.createEl("input", { type: "text" });
  addInput.setAttribute("placeholder", "New category…");
  addInput.style.cssText = "flex:1;padding:5px 8px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-secondary);color:var(--text-normal);font-size:0.9em;";
  const addBtn = addWrap.createEl("button", { text: "+ Add category" });
  addBtn.style.cssText = "padding:5px 12px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-secondary);color:var(--text-normal);font-size:0.85em;cursor:pointer;flex-shrink:0;";
  const doAdd = () => {
    const name = addInput.value.trim();
    if (!name) return;
    if (cats.some(c => c.toLowerCase() === name.toLowerCase())) { addInput.value = ""; return; }
    extraCats.push(name);
    saveExtraCats();
    recomputeCats();
    seedWorking();
    renderRows();
    render();
    addInput.value = "";
  };
  addBtn.onclick = doAdd;
  addInput.onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); doAdd(); } };

  // Footer: Cancel / Save (Save persists staged swatch values)
  const footer = card.createDiv();
  footer.style.cssText = "display:flex;gap:8px;justify-content:flex-end;margin-top:4px;";
  const btnCancel = footer.createEl("button", { text: "Cancel" });
  btnCancel.style.cssText = "padding:5px 14px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-secondary);color:var(--text-normal);cursor:pointer;";
  const btnSave = footer.createEl("button", { text: "Save" });
  btnSave.style.cssText = "padding:5px 14px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--interactive-accent);color:var(--text-on-accent);cursor:pointer;";
  btnCancel.onclick = () => backdrop.remove();
  backdrop.onclick = (e) => { if (e.target === backdrop) backdrop.remove(); };
  btnSave.onclick = () => {
    for (const cat of cats) {
      if (!working[cat]) continue;
      const sug = suggestedColor(cat);
      const l = working[cat].light, d = working[cat].dark;
      if (l !== sug.light || d !== sug.dark) customColors[cat] = { light: l, dark: d };
      else delete customColors[cat];
    }
    saveColors();
    backdrop.remove();
    render();
  };
}

// --- Board container (created once; render() restyles, empties and rebuilds it) ---
const board = dv.container.createDiv();

// Layout styles: grid lays columns into aligned rows (next row drops below the
// tallest column); masonry uses CSS multi-column so short projects let the one
// below pull up into the gap (varying heights, no row gaps). Masonry reads
// top-to-bottom down each column then across, vs. left-to-right for grid.
const GRID_STYLE    = "display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px;align-items:start;width:100%;";
const MASONRY_STYLE = "column-width:240px;column-gap:12px;width:100%;";

// --- render(): rebuilds the board from current state ---
function render() {
  board.style.cssText = state.layout === "masonry" ? MASONRY_STYLE : GRID_STYLE;
  board.empty();

  // Compute column order: filter by status and category, sort by state.sort
  let filtered = allProjects;
  if (state.status === "active") {
    filtered = filtered.where(p => p.status === "active");
  } else if (state.status === "future") {
    filtered = filtered.where(p => p.status === "future");
  } else if (state.status === "done") {
    filtered = filtered.where(p => p.status === "done");
  }
  // else "all" — no status filter
  if (state.categories !== "all") {
    const sel = new Set(state.categories);
    filtered = filtered.where(p => sel.has(String(p.category || "")));
  }

  // Helper: extract a JS timestamp from a Dataview date value (Luxon DateTime or string)
  const toTs = (dvDate) => {
    if (!dvDate) return null;
    if (dvDate && typeof dvDate.toMillis === "function") return dvDate.toMillis();
    const ms = Date.parse(String(dvDate));
    return isNaN(ms) ? null : ms;
  };

  let order = [...new Set(filtered.map(p => p.file.name))];
  if (state.sort === "name") {
    order.sort((a, b) => a.localeCompare(b));
  } else if (state.sort === "created") {
    order.sort((a, b) => {
      const ta = toTs((projDate[a] || {}).created);
      const tb = toTs((projDate[b] || {}).created);
      if (ta === null && tb === null) return 0;
      if (ta === null) return 1;
      if (tb === null) return -1;
      return tb - ta; // newest first
    });
  } else if (state.sort === "modified") {
    order.sort((a, b) => {
      const ta = toTs((projDate[a] || {}).modified);
      const tb = toTs((projDate[b] || {}).modified);
      if (ta === null && tb === null) return 0;
      if (ta === null) return 1;
      if (tb === null) return -1;
      return tb - ta; // newest first
    });
  } else if (state.sort === "priority") {
    order.sort((a, b) => {
      const pa = projPri[a] != null ? Number(projPri[a]) : Infinity;
      const pb = projPri[b] != null ? Number(projPri[b]) : Infinity;
      return (pa - pb) || a.localeCompare(b); // 1 (⏫) first; unset last
    });
  } else if (state.sort === "due") {
    order.sort((a, b) => {
      const ta = toTs(projDue[a]);
      const tb = toTs(projDue[b]);
      if (ta === null && tb === null) return a.localeCompare(b);
      if (ta === null) return 1;   // unset last
      if (tb === null) return -1;
      return (ta - tb) || a.localeCompare(b); // soonest first
    });
  }

  // Inbox: exempt from category filter, shown only when status is "active" or "all"
  if ((state.status === "active" || state.status === "all") && groups["Inbox"]) {
    order.push("Inbox");
  }

  for (const g of order) {
    const cat = projCat[g];
    const bg  = colourFor(cat);
    const fg  = textOn(bg);
    const col = board.createDiv();
    col.style.cssText = "border:1px solid var(--background-modifier-border);border-radius:8px;overflow:hidden;"
      + (state.layout === "masonry"
          ? "break-inside:avoid;-webkit-column-break-inside:avoid;display:inline-block;width:100%;margin-bottom:12px;"
          : "");

    const items = groups[g] || [];
    const head = col.createDiv();
    head.style.cssText = `background:${bg};color:${fg};padding:6px 10px;`;
    const open = items.filter(t => t.status !== "done").length;
    const titleRow = head.createDiv();
    titleRow.style.cssText = "font-weight:600;display:flex;align-items:center;gap:6px;";
    // project-name header links to the project note
    const headLink = titleRow.createEl("a", { cls: "internal-link", text: g,
      href: g, attr: { "data-href": g } });
    headLink.style.color = "inherit";
    titleRow.appendText(`  (${open})`);

    // 💤 stale badge: active projects untouched (project/task `modified`, file
    // mtime as fallback) for STALE_DAYS+ days.
    if (g !== "Inbox" && projStatus[g] === "active") {
      const pd = projDate[g] || {};
      const touchTs = Math.max(
        toTs(pd.modified) || 0,
        toTs(pd.mtime) || 0,
        ...items.map(t => toTs(t.modified) || toTs(t.file.mtime) || 0));
      if (touchTs > 0) {
        const days = Math.floor((Date.now() - touchTs) / 86400000);
        if (days >= STALE_DAYS) {
          const sleep = titleRow.createSpan({ text: "💤" });
          sleep.style.cssText = "opacity:0.7;";
          sleep.setAttribute("title", `No activity for ${days} days`);
        }
      }
    }

    if (g !== "Inbox") {
      const pStatus = projStatus[g];
      // Small square header button; first one gets pushed to the right edge.
      const mkBtn = (text, label, onClick, first) => {
        const b = titleRow.createEl("button", { text });
        b.style.cssText = "padding:0 6px;line-height:1.4;border:1px solid rgba(128,128,128,0.3);border-radius:4px;background:rgba(128,128,128,0.1);color:inherit;cursor:pointer;font-size:0.9em;flex-shrink:0;"
          + (first ? "margin-left:auto;" : "");
        b.setAttribute("aria-label", label);
        b.onclick = (e) => { e.stopPropagation(); onClick(); };
        return b;
      };
      if (pStatus === "active") {
        mkBtn("🔮", `Mark ${g} as future`, () => setProjectStatus(projPath[g], "future"), true);
        mkBtn("📥", `Archive ${g}`, () => setProjectStatus(projPath[g], "done"));
        const addBtn = mkBtn("+", `Add task to ${g}`, () => addTask(g));
        addBtn.style.fontWeight = "700";
      } else if (pStatus === "future") {
        mkBtn("▶", `Activate ${g}`, () => setProjectStatus(projPath[g], "active"), true);
        mkBtn("📥", `Archive ${g}`, () => setProjectStatus(projPath[g], "done"));
      } else { // done
        mkBtn("↩", `Unarchive ${g}`, () => setProjectStatus(projPath[g], "active"), true);
      }
    }

    // Category subtitle — clickable to change the project's category. Shown for
    // every real project (a faint "set category…" placeholder when unset); not
    // for Inbox, which isn't a project note.
    if (g !== "Inbox") {
      const sub = head.createDiv();
      sub.style.cssText = "font-size:0.8em;opacity:0.8;cursor:pointer;width:fit-content;"
        + (cat ? "" : "font-style:italic;opacity:0.55;");
      sub.setText(cat || "set category…");
      sub.setAttribute("aria-label", `Change category for ${g}`);
      sub.onmouseenter = () => { sub.style.textDecoration = "underline"; };
      sub.onmouseleave = () => { sub.style.textDecoration = "none"; };
      sub.onclick = async (e) => {
        e.stopPropagation();
        const picked = await pickCategory(cat || null);
        if (picked) setProjectCategory(projPath[g], picked);
      };
    }

    // Priority / due subtitle — clickable to edit; faint placeholder when unset.
    if (g !== "Inbox") {
      const pri = projPri[g];
      const due = projDue[g];
      const priSub = head.createDiv();
      priSub.style.cssText = "font-size:0.8em;opacity:0.8;cursor:pointer;width:fit-content;";
      const parts = [];
      if (pri != null && PRIORITY[String(pri)]) parts.push(PRIORITY[String(pri)]);
      if (due) parts.push("📅 " + fmtDue(due));
      if (parts.length) {
        priSub.setText(parts.join("  "));
      } else {
        priSub.setText("set priority / due…");
        priSub.style.fontStyle = "italic";
        priSub.style.opacity = "0.55";
      }
      priSub.setAttribute("aria-label", `Set priority/due for ${g}`);
      priSub.onmouseenter = () => { priSub.style.textDecoration = "underline"; };
      priSub.onmouseleave = () => { priSub.style.textDecoration = "none"; };
      priSub.onclick = async (e) => {
        e.stopPropagation();
        const res = await pickProjectProps(pri, due);
        if (!res) return;
        const curPriStr = pri != null ? String(pri) : null;
        if ((res.priority || null) !== curPriStr)
          await setProjectPriority(projPath[g], res.priority);
        const curDueStr = due ? (due.toFormat ? due.toFormat("yyyy-MM-dd") : String(due).slice(0, 10)) : null;
        if ((res.due || null) !== curDueStr)
          await setProjectDue(projPath[g], res.due);
      };
    }

    const body = col.createDiv();
    body.style.cssText = "padding:6px 10px;";

    // Apply show-done filter
    const visibleItems = state.showDone ? items : items.filter(t => t.status !== "done");

    if (visibleItems.length === 0) {
      const empty = body.createDiv();
      empty.style.cssText = "opacity:0.5;font-size:0.85em;font-style:italic;";
      empty.setText(items.length === 0 ? "no tasks" : "no open tasks");
    }
    const sorted = visibleItems.slice().sort((a, b) =>
      ((a.status === "done") - (b.status === "done"))            // open before done
      || (ord(a) - ord(b))                                       // then TiddlyWiki order
      || String(a.file.name).localeCompare(String(b.file.name)));
    for (const t of sorted) {
      const row = body.createDiv();
      row.style.cssText = "margin:4px 0;" + (t.status === "done" ? "opacity:0.6;" : "");
      const box = row.createEl("span", { text: t.status === "done" ? "☑ " : "☐ " });
      box.style.cssText = "cursor:pointer;user-select:none;";
      box.setAttribute("aria-label", "toggle done");
      box.onclick = () => toggle(t.file.path);
      const tlink = row.createEl("a", { cls: "internal-link", text: t.file.name,
        href: t.file.name, attr: { "data-href": t.file.name } });
      if (t.status === "done") tlink.style.textDecoration = "line-through";
      let meta = "";
      if (t.status === "done" && t.completed) meta += `  ✅ ${fmtDue(t.completed)}`;
      if (t.status !== "done" && t.due) meta += `  📅 ${fmtDue(t.due)}`;
      if (t.priority != null && PRIORITY[String(t.priority)]) meta += `  ${PRIORITY[String(t.priority)]}`;
      if (meta) {
        const m = row.createSpan();
        m.style.cssText = "opacity:0.85;font-size:0.85em;";
        m.setText(meta);
      }
    }
  }
}

// Initial render
render();
