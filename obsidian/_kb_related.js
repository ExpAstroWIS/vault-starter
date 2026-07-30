// _kb_related.js — "Related (KB)" footer, backed by the local kb_pkg HTTP
// endpoint (scripts/kb_pkg/http_server.py). Embed in a note with a single
// dataviewjs block:
//     await dv.view("obsidian/_kb_related")
//
// Reads the host note (dv.current()) for its vault-relative path, calls
// GET http://127.0.0.1:8765/related?path=<path>&k=6 via Obsidian's
// requestUrl (plain fetch is blocked by CORS from a file:// vault context;
// requestUrl bypasses that), and renders one muted line:
//     🕸 Related: [[A]] · [[B]] · [[C]] …
// (up to 6 links; each link's title attribute carries its similarity score).
//
// Fully silent on failure — this is a nice-to-have overlay, never a reason to
// break note rendering. Renders nothing (no error, no placeholder) when:
//   - running on mobile (app.isMobile) — the endpoint is localhost-only and
//     mobile devices can't reach the desktop's loopback interface;
//   - the server isn't running (connection refused / timeout);
//   - the response is malformed or empty.
//
// Requires Dataview with "Enable JavaScript Queries" on. Server is opt-in
// (see scripts/kb-related.service) — the vault must look and work identically
// whether or not it's running.

const PORT = 8765;
const K = 6;

async function fetchRelated(path) {
  const res = await requestUrl({
    url: `http://127.0.0.1:${PORT}/related?path=${encodeURIComponent(path)}&k=${K}`,
    method: "GET",
    throw: false,
  });
  if (!res || res.status !== 200) return null;
  try {
    const data = typeof res.json === "object" ? res.json : JSON.parse(res.text);
    return Array.isArray(data.related) ? data.related : null;
  } catch (e) {
    return null;
  }
}

(async () => {
  try {
    if (app.isMobile) return;

    const path = dv.current()?.file?.path;
    if (!path) return;

    const related = await fetchRelated(path);
    if (!related || related.length === 0) return;

    const line = dv.container.createDiv();
    line.style.cssText = "opacity:0.8;font-size:0.9em;margin-top:1em;";
    line.appendText("🕸 Related: ");

    related.slice(0, K).forEach((r, i) => {
      if (i > 0) line.appendText(" · ");
      const name = r.title || r.path.split("/").pop().replace(/\.md$/, "");
      const link = line.createEl("a", {
        cls: "internal-link",
        text: name,
        href: r.path,
        attr: { "data-href": r.path },
      });
      if (typeof r.score === "number") link.setAttribute("title", String(r.score));
    });
  } catch (e) {
    // Never throw into the note — degrade to no render.
  }
})();
