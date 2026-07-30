---
title: Home
aliases:
  - Home
  - Table of Contents
cssclasses:
  - max
  - projectify-wide
  - props-collapsed
tags:
  - MOC
---

```dataviewjs
// Status bar (always shown, no header): Claude Code launchers + quick-capture
// buttons + last maintenance run + vault stats.
const bar = dv.container.createDiv();
bar.style.cssText = "display:flex;flex-wrap:wrap;align-items:center;gap:14px;padding:8px 10px;margin-bottom:10px;background:var(--background-secondary);border:1px solid var(--background-modifier-border);border-radius:6px;font-size:0.9em;";

function notice(msg, timeout) { try { const { Notice } = require("obsidian"); new Notice(msg, timeout); } catch (e) {} }

// --- Claude Code launchers: desktop-only (they hand off to an external app or
//     terminal, which isn't available or meaningful on mobile). ---
if (!app.isMobile) {
  const basePath = app.vault.adapter.basePath;

  // Which launcher the member picked in vault.config.yaml (`launcher: desktop`
  // or `launcher: terminal`, written by /setup). A missing file or key — and any
  // value we don't recognise — means "desktop", the default.
  async function launcherPref() {
    try {
      const raw = await app.vault.adapter.read("vault.config.yaml");
      const m = raw.match(/^[ \t]*launcher[ \t]*:[ \t]*["']?(desktop|terminal)["']?[ \t]*$/mi);
      return m ? m[1].toLowerCase() : "desktop";
    } catch (e) {
      return "desktop";      // no vault.config.yaml yet (setup not run)
    }
  }

  // claude://      → the Claude desktop app opens a Claude Code session on this
  //                  folder. Needs the desktop app installed to register the scheme.
  // claude-cli://  → Claude Code opens in a terminal; cross-platform.
  // Either way the prompt arrives PRE-FILLED — you press Enter to run it.
  const desktopUrl  = (arg) => "claude://code/new?folder=" + encodeURIComponent(basePath)
    + "&q=" + encodeURIComponent(arg);
  const terminalUrl = (arg) => "claude-cli://open?cwd=" + encodeURIComponent(basePath)
    + "&q=" + encodeURIComponent(arg);

  // openExternal returns a Promise that rejects when no handler is registered
  // for the scheme (and can throw outright if electron isn't reachable).
  const openUrl = (url) => {
    const { shell } = require("electron");
    return Promise.resolve(shell.openExternal(url));
  };

  const launchClaude = async (arg, label) => {
    const pref = await launcherPref();
    const chain = pref === "terminal" ? [terminalUrl] : [desktopUrl, terminalUrl];
    for (const makeUrl of chain) {
      const url = makeUrl(arg);
      try {
        await openUrl(url);
        return;
      } catch (e) {
        console.debug("Home launcher: " + label + " could not open " + url, e);
      }
    }
    notice("Couldn't launch Claude Code — open a terminal in the vault folder "
      + "and run: claude " + arg, 10000);
  };

  const mkLauncher = (text, title, onClick) => {
    const b = bar.createEl("button", { text, attr: { title } });
    b.style.cssText = "padding:4px 10px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-primary);color:var(--text-normal);cursor:pointer;";
    b.onclick = onClick;
    return b;
  };

  // --- Maintenance button ---
  mkLauncher("🧹",
    "Runs the notebook-maintenance skill, which asks whether to do an incremental or full pass. Opens Claude Code with the prompt pre-filled — press Enter to run it.",
    () => launchClaude("/notebook-maintenance", "maintenance"));

  // --- Weekly-review button ---
  mkLauncher("📋",
    "Runs the weekly-review skill. Opens Claude Code with the prompt pre-filled — press Enter to run it.",
    () => launchClaude("/weekly-review", "weekly review"));

  // --- Ask button: prompt for a question, then launch the ask skill ---
  mkLauncher("❓ Ask",
    "Ask a research question answered from this vault's own notes. Opens Claude Code with the prompt pre-filled — press Enter to run it.",
    () => {
      try {
        const { Modal } = require("obsidian");
        const modal = new Modal(app);
        modal.titleEl.setText("❓ Ask the vault");
        // dir=auto so non-English (e.g. RTL) questions render correctly.
        const input = modal.contentEl.createEl("input",
          { type: "text", attr: { placeholder: "e.g. which papers discuss white dwarf pollution?", dir: "auto" } });
        input.style.cssText = "width:100%;margin-bottom:10px;";
        const go = () => {
          const q = input.value.trim();
          modal.close();
          launchClaude(q ? "/ask " + q : "/ask", "ask");
        };
        input.addEventListener("keydown", (ev) => { if (ev.key === "Enter") go(); });
        const goBtn = modal.contentEl.createEl("button", { text: "Ask" });
        goBtn.style.cssText = "padding:4px 10px;cursor:pointer;";
        goBtn.onclick = go;
        modal.open();
        setTimeout(() => input.focus(), 0);
      } catch (e) {
        notice("Could not open ask prompt: " + (e.message || e));
      }
    });
}

// --- New-note buttons: create a pre-tagged stub and open it. Maintenance (🧹)
//     later routes `digest` notes to newpaper and `projectify` notes to note2project.
const stamp = () => {
  const d = new Date(), p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
    + `T${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
};
async function newNote(prefix, body) {
  try {
    const iso = stamp();
    const label = iso.slice(0, 10) + " " + iso.slice(11, 16).replace(":", "");
    let path = `obsidian/${prefix} ${label}.md`, i = 2;
    while (await app.vault.adapter.exists(path)) path = `obsidian/${prefix} ${label} ${i++}.md`;
    const file = await app.vault.create(path, body(iso));
    await app.workspace.getLeaf(true).openFile(file);
  } catch (e) {
    notice("Could not create note: " + (e.message || e));
  }
}

const mkStubBtn = (text, title, onClick) => {
  const b = bar.createEl("button", { text, attr: { title } });
  b.style.cssText = "padding:4px 10px;border:1px solid var(--background-modifier-border);border-radius:4px;background:var(--background-primary);color:var(--text-normal);cursor:pointer;";
  b.onclick = onClick;
  return b;
};

mkStubBtn("📄 Paper",
  "New paper-digest note (tag: digest). Paste an ADS bibcode, arXiv id/URL, or DOI, then run maintenance (🧹) to import it.",
  () => newNote("Digest", (iso) =>
    `---\ntags:\n  - digest\ncreated: "${iso}"\nmodified: "${iso}"\n---\n\n`
    + `Paste an ADS bibcode, arXiv id/URL, or DOI here, then run maintenance (🧹) to import.\n`));

mkStubBtn("🗂 Project",
  "New project-todo note (tag: projectify). Add a title and a checklist, then run maintenance (🧹) to turn it into a project + task notes on the board below.",
  () => newNote("New project", (iso) =>
    `---\ntags:\n  - projectify\ncreated: "${iso}"\nmodified: "${iso}"\n---\n\n`
    + `# Project name\n\n- [ ] first task\n- [ ] second task\n`));

mkStubBtn("➕ Inbox",
  "New inbox capture (tag: Inbox). Triage it later from the board's Inbox column.",
  () => newNote("Inbox", (iso) =>
    `---\ntags:\n  - Inbox\ncreated: "${iso}"\nmodified: "${iso}"\n---\n\n`));

// --- Last maintenance run (read .claude/maintenance-state.json; dotfolder OK via
//     the adapter). The file only exists once maintenance has run at least once. ---
const runSpan = bar.createSpan({ text: "Last maintenance: …" });
(async () => {
  let text = "never";
  try {
    const raw = await app.vault.adapter.read(".claude/maintenance-state.json");
    const lastRun = JSON.parse(raw).last_run;
    if (lastRun) {
      const d0 = new Date(lastRun), now = new Date();
      const dayStart = (x) => Date.UTC(x.getFullYear(), x.getMonth(), x.getDate());
      const days = Math.round((dayStart(now) - dayStart(d0)) / 86400000);
      const rel = days <= 0 ? "today" : days === 1 ? "yesterday" : `${days} days ago`;
      text = `${String(lastRun).slice(0, 10)} ${String(lastRun).slice(11, 16)} (${rel})`;
    }
  } catch (e) { /* missing/unreadable -> never */ }
  runSpan.setText("Last maintenance: " + text);
})();

// --- Vault stats (right-aligned). Every count is 0 in a brand-new vault. ---
const notes    = dv.pages().length;
const papers   = dv.pages('"obsidian/papers"').where(p => p.paper_title).length;
const toRead   = dv.pages('"obsidian/papers"').where(p => p.read_status === "to-read").length;
const projects = dv.pages("#Project or #SubProject").where(p => p.status === "active").length;
const open     = dv.pages("#todo or #task").where(t => t.status === "todo").length;
const concepts = dv.pages("#Concept").length;
const stats = bar.createSpan();
stats.style.cssText = "margin-left:auto;opacity:0.85;";
stats.appendText(`📝 ${notes} notes · 📄 ${papers} papers · `);
stats.createEl("a", { cls: "internal-link", text: `📚 ${toRead} to read`,
  href: "obsidian/Reading queue.md", attr: { "data-href": "obsidian/Reading queue.md" } });
stats.appendText(` · 🗂 ${projects} active projects · ☑ ${open} open tasks · 🧩 ${concepts} concepts`);

// --- Serendipity: deterministic daily pick of a note untouched > 1 year.
//     Renders nothing until the vault has notes that old. ---
const hasTagS = (p, t) => { const e = p.file.etags; return e ? e.includes(t) : false; };
const staleCutoff = dv.luxon.DateTime.now().minus({ days: 365 });
const stale = dv.pages('"obsidian"')
  .where(p => p.file.mtime && p.file.mtime < staleCutoff
    && !hasTagS(p, "#MOC") && !hasTagS(p, "#todo") && !hasTagS(p, "#task") && !hasTagS(p, "#Concept")
    && !p.file.name.endsWith(" - BibTeX"))
  .array()
  .sort((a, b) => a.file.path.localeCompare(b.file.path));
if (stale.length > 0) {
  const daysSinceEpoch = Math.floor(Date.now() / 86400000);
  const pick = stale[daysSinceEpoch % stale.length];
  const serendipity = bar.createSpan();
  serendipity.style.cssText = "opacity:0.85;";
  serendipity.appendText("🎲 Remember this? ");
  serendipity.createEl("a", { cls: "internal-link", text: pick.file.name,
    href: pick.file.path, attr: { "data-href": pick.file.path } });
  serendipity.appendText(` (last touched ${pick.file.mtime.toFormat("yyyy-MM-dd")})`);
}
```

```dataviewjs
// Agenda + Recently touched (collapsible panel, collapsed by default): due-dated
// agenda (left) + recently-touched notes (right). Both show "— none —" when empty.
const nameOf = (pr) => { if (Array.isArray(pr)) pr = pr[0]; return pr?.path ? pr.path.split("/").pop().replace(/\.md$/, "") : (pr ?? ""); };
const ms  = (d) => (d && d.toMillis) ? d.toMillis() : Infinity;
const fmt = (d) => (d && d.toFormat) ? d.toFormat("yyyy-MM-dd") : "";
const PRI = { "1": "⏫", "2": "🔼", "3": "🔽" };
const link = (target, display) => ({ link: target, display: display ?? target });

// Build a plain HTML table; cells are strings or {link, display} objects.
// width:100% + table-layout:fixed + wrapping cells keep long note titles from
// overflowing the column (which would balloon the block's auto-margins and shove
// the whole panel right).
function renderTable(parent, headers, rows) {
  const table = parent.createEl("table", { cls: "dataview table-view-table" });
  table.style.cssText = "width:100%;table-layout:fixed;";
  const wrapCell = (td) => { td.style.whiteSpace = "normal"; td.style.overflowWrap = "anywhere"; };
  const htr = table.createEl("thead").createEl("tr");
  for (const h of headers) { const th = htr.createEl("th", { text: h }); wrapCell(th); }
  const tbody = table.createEl("tbody");
  if (rows.length === 0) {
    const td = tbody.createEl("tr").createEl("td", { text: "— none —" });
    td.setAttribute("colspan", String(headers.length));
    td.style.opacity = "0.5";
    return;
  }
  for (const r of rows) {
    const tr = tbody.createEl("tr");
    for (const cell of r) {
      const td = tr.createEl("td");
      wrapCell(td);
      if (cell && typeof cell === "object" && cell.link) {
        td.createEl("a", { cls: "internal-link", text: String(cell.display),
          href: cell.link, attr: { "data-href": cell.link } });
      } else {
        td.setText(cell == null ? "" : String(cell));
      }
    }
  }
}

// Custom collapsible. Avoids the native <details> element, which the Minimal
// theme indents via its .el-pre wrapper (margin-left).
const panel = dv.container.createDiv();
panel.style.cssText = "display:flex;flex-wrap:wrap;align-items:center;gap:14px;padding:8px 10px;margin-bottom:10px;background:var(--background-secondary);border:1px solid var(--background-modifier-border);border-radius:6px;font-size:0.9em;";

const header = panel.createDiv();
header.style.cssText = "cursor:pointer;font-weight:600;user-select:none;display:flex;align-items:center;gap:6px;";
const caret = header.createSpan({ text: "▶" });
header.createSpan({ text: "📅 Agenda · 📥 Recently touched" });

const body = panel.createDiv();
body.style.cssText = "display:none;margin-top:8px;";
header.onclick = () => {
  const open = body.style.display === "none";
  body.style.display = open ? "block" : "none";
  caret.setText(open ? "▼" : "▶");
};

const row = body.createDiv();
row.style.cssText = "display:flex;flex-wrap:wrap;gap:18px;align-items:flex-start;";
const colA = row.createDiv(); colA.style.cssText = "flex:1 1 320px;min-width:0;";
const colB = row.createDiv(); colB.style.cssText = "flex:1 1 320px;min-width:0;";

// --- Agenda: open tasks WITH a due date, by due date then task_order ---
colA.createEl("h3", { text: "📅 Agenda" });
const agenda = dv.pages("#todo or #task")
  .where(t => t.status === "todo" && t.due).array()
  .sort((a, b) => (ms(a.due) - ms(b.due)) || ((a.task_order ?? Infinity) - (b.task_order ?? Infinity)));
renderTable(colA, ["Task", "Project", "Due", "Pri"], agenda.map(t => [
  link(t.file.name), nameOf(t.project), fmt(t.due), PRI[String(t.priority)] ?? ""
]));

// --- Recently touched: last 14 days, excludes tasks & MOCs, newest first ---
colB.createEl("h3", { text: "📥 Recently touched" });
const cutoff = dv.luxon.DateTime.now().startOf("day").minus({ days: 14 });
const hasTag = (p, t) => { const e = p.file.etags; return e ? e.includes(t) : false; };
const recent = dv.pages('"obsidian"')
  .where(p => p.file.mtime && p.file.mtime >= cutoff
    && !hasTag(p, "#MOC") && !hasTag(p, "#todo") && !hasTag(p, "#task")).array()
  .sort((a, b) => b.file.mtime.toMillis() - a.file.mtime.toMillis())
  .slice(0, 20);
renderTable(colB, ["Note", "Modified"], recent.map(p => [
  link(p.file.name), fmt(p.file.mtime)
]));
```

## Projects

```dataviewjs
await dv.view("obsidian/_projectify_board")
```

## My research areas

Claude fills this list in when you run `/setup` (your answers live in `vault.config.yaml`).

- {{RESEARCH_AREAS}}

## Find

- **Bases** — [[Papers.base|📄 Papers]] is a live table view over your paper notes' frontmatter; [[Reading queue|📚 Reading queue]] is the interactive to-read list behind the 📚 stat above.
- **Search** — `Ctrl/Cmd+Shift+F` opens the core search; Omnisearch (open the command palette and type "Omnisearch") ranks fuzzy matches across the whole vault.
- **Backlinks** — every note lists linked & unlinked mentions in the right sidebar; Strange New Worlds shows inline reference counts.
- **Graph** — `Ctrl/Cmd+G` for the global graph; each note also has a local graph view.

> [!info]+ 🧰 Meta
> [[CLAUDE]] — the conventions Claude follows in this vault · `GETTING-STARTED.md` — the daily workflow · run `/setup` in Claude Code to personalize the vault
