// _reading_queue.js — interactive reading queue over paper-note `read_status`
// frontmatter (to-read | skimmed | read). Embed in a note with:
//     await dv.view("obsidian/_reading_queue")
//
// Two sections rendered into dv.container:
//   Queue — papers marked to-read/skimmed, with per-row ✓ read / 👁 skimmed /
//           ✕ remove buttons + a batch button. A sort selector (persisted in
//           localStorage) picks priority (default), date added, or paper year,
//           and a collapsible multi-select tag-chip bar filters the queue to
//           papers carrying ANY selected tag (also persisted). The batch
//           button acts on the filtered set.
//   Add   — filename filter (min 2 chars) over papers with no read_status
//           (BibTeX notes excluded), with per-row ➕ and a batch button.
//
// Frontmatter mutations are surgical (app.vault.process + anchored regex on
// the --- block), same conventions as _projectify_board.js: never rewrite the
// whole block, bump `modified` preserving its quote style, pad()-built local
// ISO timestamps. Dataview re-renders the view on save; the filter text
// survives re-renders via localStorage.

const pad = (n) => String(n).padStart(2, "0");
function nowIso() {
  const d = new Date();
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}` +
    `T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}

// Set read_status to "to-read" | "skimmed" | "read", or remove it (null).
async function setReadStatus(path, value) {
  const file = app.vault.getAbstractFileByPath(path);
  if (!file) return;
  await app.vault.process(file, (content) => {
    const m = content.match(/^(---\n)([\s\S]*?)(\n---)/);
    if (!m) return content;
    let fm = m[2];
    if (value == null) {
      fm = fm.replace(/^read_status:.*\r?\n?/m, "");
    } else if (/^read_status:.*$/m.test(fm)) {
      fm = fm.replace(/^read_status:.*$/m, `read_status: ${value}`);
    } else {
      fm = fm + `\nread_status: ${value}`;
    }
    fm = fm.replace(/^(modified:[ \t]*)(["']?).*?\2[ \t]*$/m, `$1$2${nowIso()}$2`);
    return m[1] + fm + m[3] + content.slice(m[0].length);
  });
}

const root = dv.container;
const FILTER_KEY = "reading-queue-filter";
const SORT_KEY = "reading-queue-sort";
const BTN_STYLE = "font-size:0.85em;padding:1px 8px;";
const BADGE = { "to-read": "📚 to-read", "skimmed": "👁 skimmed" };
const PRI_ICON = { "1": "⏫", "2": "🔼", "3": "🔽" };

function noteLink(el, page) {
  el.createEl("a", { cls: "internal-link", text: page.file.name,
    href: page.file.path, attr: { "data-href": page.file.path } });
}

// --- Queue section ---
const queued = dv.pages('"obsidian/papers"')
  .where(p => p.read_status === "to-read" || p.read_status === "skimmed")
  .array();

// Frontmatter dates arrive as Luxon DateTime (Dataview-parsed) or raw strings.
const addedMs = (p) => {
  const d = p.created;
  if (!d) return 0;
  if (typeof d.toMillis === "function") return d.toMillis();
  const ms = Date.parse(String(d));
  return isNaN(ms) ? 0 : ms;
};
const byName = (a, b) => a.file.name.localeCompare(b.file.name);
const SORTS = {
  "priority": {
    label: "⏫ priority",
    cmp: (a, b) => {
      const pa = Number(a.priority) || 9, pb = Number(b.priority) || 9;
      return pa !== pb ? pa - pb : byName(a, b);
    },
  },
  "added-desc": { label: "🕐 added (newest)",
    cmp: (a, b) => addedMs(b) - addedMs(a) || byName(a, b) },
  "added-asc": { label: "🕐 added (oldest)",
    cmp: (a, b) => addedMs(a) - addedMs(b) || byName(a, b) },
  "year-desc": { label: "📅 year (newest)",
    cmp: (a, b) => (Number(b.paper_year) || 0) - (Number(a.paper_year) || 0) || byName(a, b) },
};
let sortMode = "priority";
try { sortMode = localStorage.getItem(SORT_KEY) || "priority"; } catch (e) { /* private mode */ }
if (!SORTS[sortMode]) sortMode = "priority";

// Tag filter (multi-select, OR semantics): chips over the union of tags on
// queued papers, housekeeping tags excluded. Selection persists in localStorage.
const TAGS_KEY = "reading-queue-tags";
const TAG_EXCLUDE = new Set(["Papers", "Bibtex"]);
const tagsOf = (p) => {
  let t = p.tags ?? [];
  if (!Array.isArray(t)) t = [t];
  return t.map(String).filter(x => x && !TAG_EXCLUDE.has(x));
};
let selectedTags = new Set();
try {
  const saved = JSON.parse(localStorage.getItem(TAGS_KEY) || "[]");
  if (Array.isArray(saved)) selectedTags = new Set(saved.map(String));
} catch (e) { /* private mode / bad JSON */ }
const saveTags = () => {
  try { localStorage.setItem(TAGS_KEY, JSON.stringify([...selectedTags])); } catch (e) { /* private mode */ }
};

const tagCounts = new Map();
for (const p of queued) for (const t of tagsOf(p)) tagCounts.set(t, (tagCounts.get(t) || 0) + 1);
for (const t of [...selectedTags]) if (!tagCounts.has(t)) selectedTags.delete(t);

const visibleQueue = () => (selectedTags.size === 0
  ? queued.slice()
  : queued.filter(p => tagsOf(p).some(t => selectedTags.has(t))))
  .sort(SORTS[sortMode].cmp);

const qHead = root.createEl("div");
qHead.style.cssText = "display:flex;align-items:baseline;gap:12px;margin:4px 0 8px;flex-wrap:wrap;";
const qCount = qHead.createEl("strong", { text: `Queue (${queued.length})` });
let btnAllRead = null;
if (queued.length > 0) {
  const sortSel = qHead.createEl("select");
  sortSel.style.cssText = BTN_STYLE;
  sortSel.setAttr("aria-label", "sort queue by");
  for (const [key, s] of Object.entries(SORTS)) {
    const opt = sortSel.createEl("option", { text: s.label, value: key });
    if (key === sortMode) opt.selected = true;
  }
  sortSel.onchange = () => {
    sortMode = sortSel.value;
    try { localStorage.setItem(SORT_KEY, sortMode); } catch (e) { /* private mode */ }
    renderQueue();
  };
  btnAllRead = qHead.createEl("button", { text: "✓ mark all read" });
  btnAllRead.style.cssText = BTN_STYLE;
  btnAllRead.onclick = async () => {
    btnAllRead.disabled = true;
    for (const p of visibleQueue()) await setReadStatus(p.file.path, "read");
  };
}

// Collapsible tag-chip bar (only when there is a queue to filter).
let tagSummary = null, chipsDiv = null;
if (queued.length > 0 && tagCounts.size > 0) {
  const tagDetails = root.createEl("details");
  tagDetails.style.cssText = "margin:0 0 8px;";
  if (selectedTags.size > 0) tagDetails.setAttr("open", "");
  tagSummary = tagDetails.createEl("summary");
  tagSummary.style.cssText = "cursor:pointer;font-size:0.85em;opacity:0.8;";
  chipsDiv = tagDetails.createEl("div");
  chipsDiv.style.cssText =
    "display:flex;flex-wrap:wrap;gap:4px;margin:6px 0 2px;max-height:10em;overflow-y:auto;";
}

function renderTagChips() {
  if (!chipsDiv) return;
  tagSummary.setText("🏷 filter by tag" +
    (selectedTags.size ? ` — ${selectedTags.size} selected` : ""));
  chipsDiv.empty();
  const entries = [...tagCounts.entries()]
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  for (const [tag, n] of entries) {
    const on = selectedTags.has(tag);
    const chip = chipsDiv.createEl("button", { text: `${tag} (${n})` });
    chip.style.cssText = BTN_STYLE + "border-radius:1em;" +
      (on ? "background:var(--interactive-accent);color:var(--text-on-accent);" : "");
    chip.setAttr("aria-pressed", String(on));
    chip.onclick = () => {
      if (on) selectedTags.delete(tag); else selectedTags.add(tag);
      saveTags();
      renderTagChips();
      renderQueue();
    };
  }
  if (selectedTags.size > 0) {
    const clear = chipsDiv.createEl("button", { text: "✕ clear tags" });
    clear.style.cssText = BTN_STYLE + "border-radius:1em;";
    clear.onclick = () => {
      selectedTags.clear();
      saveTags();
      renderTagChips();
      renderQueue();
    };
  }
}

const queueDiv = root.createEl("div");
function renderQueue() {
  queueDiv.empty();
  if (queued.length === 0) {
    const empty = queueDiv.createEl("div", { text: "The queue is empty — add papers below." });
    empty.style.cssText = "opacity:0.7;margin:2px 0 8px;";
    return;
  }
  const shown = visibleQueue();
  qCount.setText(selectedTags.size
    ? `Queue (${shown.length}/${queued.length})`
    : `Queue (${queued.length})`);
  if (btnAllRead) {
    btnAllRead.setText(`✓ mark all ${shown.length} read`);
    btnAllRead.style.display = shown.length ? "" : "none";
  }
  if (shown.length === 0) {
    const none = queueDiv.createEl("div", { text: "No queued papers match the selected tags." });
    none.style.cssText = "opacity:0.7;margin:2px 0 8px;";
    return;
  }
  for (const p of shown) {
    const row = queueDiv.createEl("div");
    row.style.cssText = "display:flex;align-items:center;gap:8px;padding:2px 0;flex-wrap:wrap;";
    const pri = PRI_ICON[String(p.priority)] ? PRI_ICON[String(p.priority)] + " " : "";
    const badge = row.createEl("span", { text: pri + (BADGE[p.read_status] || p.read_status) });
    badge.style.cssText = "opacity:0.75;font-size:0.85em;min-width:7em;";
    const bRead = row.createEl("button", { text: "✓ read" });
    bRead.style.cssText = BTN_STYLE;
    bRead.onclick = () => setReadStatus(p.file.path, "read");
    const bSkim = row.createEl("button", { text: "👁 skimmed" });
    bSkim.style.cssText = BTN_STYLE;
    if (p.read_status === "skimmed") bSkim.disabled = true;
    bSkim.onclick = () => setReadStatus(p.file.path, "skimmed");
    const bDrop = row.createEl("button", { text: "✕" });
    bDrop.style.cssText = BTN_STYLE;
    bDrop.setAttr("aria-label", "remove from queue (clears read_status)");
    bDrop.onclick = () => setReadStatus(p.file.path, null);
    noteLink(row, p);
  }
}
renderTagChips();
renderQueue();

// --- Add section ---
root.createEl("hr");
const aHead = root.createEl("div");
aHead.style.cssText = "margin:4px 0 6px;";
aHead.createEl("strong", { text: "Add papers" });

const input = root.createEl("input", { type: "text",
  placeholder: "type ≥2 characters of a paper filename…" });
input.style.cssText = "width:min(28em,100%);margin-bottom:6px;";
try { input.value = localStorage.getItem(FILTER_KEY) || ""; } catch (e) { /* private mode */ }

const listDiv = root.createEl("div");

// Papers with no read_status at all (unknown ≠ unread); BibTeX notes excluded.
const candidates = dv.pages('"obsidian/papers"')
  .where(p => !p.read_status && !p.file.name.endsWith(" - BibTeX"))
  .array()
  .sort((a, b) => a.file.name.localeCompare(b.file.name));

const SHOW_MAX = 50;
function renderList() {
  listDiv.empty();
  const f = input.value.trim().toLowerCase();
  if (f.length < 2) {
    const hint = listDiv.createEl("div", { text: `${candidates.length} papers available — type to filter.` });
    hint.style.cssText = "opacity:0.6;font-size:0.85em;";
    return;
  }
  const matches = candidates.filter(p => p.file.name.toLowerCase().includes(f));
  const head = listDiv.createEl("div");
  head.style.cssText = "display:flex;align-items:baseline;gap:12px;margin:2px 0 6px;";
  const count = head.createEl("span", { text: `${matches.length} match${matches.length === 1 ? "" : "es"}` });
  count.style.cssText = "opacity:0.75;font-size:0.85em;";
  if (matches.length > 0) {
    const btnAllAdd = head.createEl("button", { text: `➕ queue all ${matches.length}` });
    btnAllAdd.style.cssText = BTN_STYLE;
    btnAllAdd.onclick = async () => {
      btnAllAdd.disabled = true;
      for (const p of matches) await setReadStatus(p.file.path, "to-read");
    };
  }
  for (const p of matches.slice(0, SHOW_MAX)) {
    const row = listDiv.createEl("div");
    row.style.cssText = "display:flex;align-items:center;gap:8px;padding:2px 0;flex-wrap:wrap;";
    const bAdd = row.createEl("button", { text: "➕ to-read" });
    bAdd.style.cssText = BTN_STYLE;
    bAdd.onclick = () => setReadStatus(p.file.path, "to-read");
    noteLink(row, p);
  }
  if (matches.length > SHOW_MAX) {
    const more = listDiv.createEl("div", { text: `…and ${matches.length - SHOW_MAX} more — narrow the filter (➕ queue all still queues every match).` });
    more.style.cssText = "opacity:0.6;font-size:0.85em;";
  }
}
input.oninput = () => {
  try { localStorage.setItem(FILTER_KEY, input.value); } catch (e) { /* private mode */ }
  renderList();
};
renderList();
