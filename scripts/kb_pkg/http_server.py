"""Tiny localhost HTTP endpoint exposing "related notes" over the KB index.

    python -m kb_pkg.http_server [--port 8765]

Binds 127.0.0.1 only — this is a personal research vault; the index (and the
note text it embeds) must never be reachable off-box.

Endpoints:
    GET /related?path=<vault-relative .md path>&k=8
        -> {"related": [{"title", "path", "score"}, ...]}
    GET /health
        -> {"ok": true, "chunks": N}

Strategy for /related (see docs/superpowers/specs/2026-07-02-kb-related-footer-design.md):
1. Look up all indexed chunks for the note (source_id == path relative to
   obsidian/). If any exist, average their vectors and run a nearest-neighbor
   search against that averaged vector ("chunk-vector-average").
2. Otherwise (note not yet indexed / zero chunks), fall back to a semantic
   text search using the note's title + first ~500 chars as the query.
In both cases: drop the note itself, drop its own "- BibTeX" twin note, and
collapse multiple chunk hits from the same source down to that source's best
(lowest-distance) score.

This module is imported by `obsidian/_kb_related.js` indirectly (via HTTP,
not directly) — it has no Obsidian-side dependency. It DOES depend on
kb_pkg's heavier deps (lancedb, sentence-transformers) which live in a
separate conda env from the one running the rest of this repo's tooling;
those imports are deferred into functions/methods so this module can be
imported (and its pure ranking helpers unit-tested) without them installed.
"""
import argparse
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

BIBTEX_SUFFIX = " - BibTeX"


def note_title(source_id: str) -> str:
    """Vault display title for a note source_id (its filename, no extension)."""
    name = source_id.rsplit("/", 1)[-1]
    return name[:-3] if name.endswith(".md") else name


def bibtex_twin(source_id: str) -> str | None:
    """The paired '<Title> - BibTeX.md' source_id for a paper note, else None."""
    if source_id.endswith(".md") and not source_id.endswith(BIBTEX_SUFFIX + ".md"):
        return source_id[:-3] + BIBTEX_SUFFIX + ".md"
    return None


def average_vector(vectors: list[list[float]]) -> list[float]:
    """Element-wise mean of one or more equal-length vectors."""
    if not vectors:
        raise ValueError("average_vector requires at least one vector")
    n = len(vectors)
    dim = len(vectors[0])
    out = [0.0] * dim
    for vec in vectors:
        for i in range(dim):
            out[i] += vec[i]
    return [v / n for v in out]


def fallback_query_text(title: str, body: str, chars: int = 500) -> str:
    """Query text for the search fallback: title + first ~500 chars of body."""
    return f"{title}\n{body[:chars]}"


def collapse_to_best_per_source(hits: list[dict]) -> list[dict]:
    """Collapse multiple chunk hits from one source_id to its best (lowest
    distance / highest similarity) score, preserving first-seen order among
    winners for a stable tie-break, then sorted by score ascending (lancedb
    distances: lower == more similar)."""
    best: dict[str, dict] = {}
    for hit in hits:
        sid = hit["source_id"]
        score = hit.get("score")
        cur = best.get(sid)
        if cur is None or _better(score, cur.get("score")):
            best[sid] = hit
    return sorted(best.values(), key=lambda h: _sort_key(h.get("score")))


def _better(score, current) -> bool:
    """True if `score` beats `current` (lower distance wins); None never wins
    over a real score, but wins over another None only via later-hit order."""
    if current is None:
        return score is not None
    if score is None:
        return False
    return score < current


def _sort_key(score):
    return score if score is not None else float("inf")


def filter_related(hits: list[dict], self_source_id: str, k: int) -> list[dict]:
    """Full pure pipeline: drop self + its BibTeX twin, collapse, cap at k."""
    twin = bibtex_twin(self_source_id)
    excluded = {self_source_id}
    if twin:
        excluded.add(twin)
    filtered = [h for h in hits if h["source_id"] not in excluded]
    collapsed = collapse_to_best_per_source(filtered)
    return collapsed[:k]


def to_related_payload(hits: list[dict]) -> list[dict]:
    """Shape collapsed hits into the JSON-facing {title, path, score} form."""
    out = []
    for h in hits:
        source_id = h["source_id"]
        path = h.get("note_path") or source_id
        title = h.get("title") or note_title(source_id)
        out.append({"title": title, "path": path, "score": h.get("score")})
    return out


# --------------------------------------------------------------------------
# Server (imports kb_pkg's heavier deps lazily so this module stays importable
# — and the pure helpers above stay unit-testable — without them installed).
# --------------------------------------------------------------------------

class RelatedFinder:
    """Wraps a Store + Embedder to answer /related queries. Constructed lazily
    so importing this module never requires lancedb/sentence-transformers."""

    def __init__(self, store=None, embedder=None):
        self._store = store
        self._embedder = embedder

    @property
    def store(self):
        if self._store is None:
            from . import config
            from .store import Store
            self._store = Store(config.INDEX_DIR)
        return self._store

    @property
    def embedder(self):
        if self._embedder is None:
            from .embed import Embedder
            # CPU per DECISIONS 2026-07-01 (KB_DEVICE default) — this is a
            # small always-on-ish endpoint, not a bulk-index build, so it
            # never opts into "auto" GPU selection like index.py does.
            self._embedder = Embedder()
        return self._embedder

    def chunk_count(self) -> int:
        tbl = self.store._table()
        return tbl.count_rows() if tbl is not None else 0

    def _chunks_for_source(self, source_id: str) -> list[dict]:
        tbl = self.store._table()
        if tbl is None:
            return []
        sid = source_id.replace("'", "''")
        return tbl.search().where(f"source_id = '{sid}'").to_list()

    def related(self, path: str, k: int = 8) -> list[dict]:
        """path is vault-relative, e.g. 'obsidian/IK Peg.md'; source_id strips
        the leading 'obsidian/'."""
        source_id = path[len("obsidian/"):] if path.startswith("obsidian/") else path
        rows = self._chunks_for_source(source_id)
        fetch_k = max(k + 5, 20)  # over-fetch: self + BibTeX twin + dup sources get filtered

        if rows:
            vectors = [r["vector"] for r in rows]
            query_vec = average_vector(vectors)
            hits = self.store.search(query_vec, fetch_k)
        else:
            title = note_title(source_id)
            body = ""
            try:
                from . import config
                note_path = config.NOTES_DIR / source_id
                if note_path.exists():
                    body = note_path.read_text(encoding="utf-8")
            except OSError:
                body = ""
            query_text = fallback_query_text(title, body)
            query_vec = self.embedder.embed_query(query_text)
            hits = self.store.search(query_vec, fetch_k)

        related_hits = filter_related(hits, source_id, k)
        return to_related_payload(related_hits)


_finder: RelatedFinder | None = None


def _get_finder() -> RelatedFinder:
    global _finder
    if _finder is None:
        _finder = RelatedFinder()
    return _finder


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # noqa: A003 - quiet; avoid leaking paths to stderr
        pass

    def _send_json(self, obj: dict, status: int = 200) -> None:
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802 - BaseHTTPRequestHandler API
        parts = urlsplit(self.path)
        qs = parse_qs(parts.query)
        try:
            if parts.path == "/health":
                self._send_json({"ok": True, "chunks": _get_finder().chunk_count()})
                return
            if parts.path == "/related":
                path = (qs.get("path") or [""])[0]
                if not path:
                    self._send_json({"error": "missing 'path' parameter"}, status=400)
                    return
                k = int((qs.get("k") or ["8"])[0])
                related = _get_finder().related(path, k=k)
                self._send_json({"related": related})
                return
            self._send_json({"error": "not found"}, status=404)
        except Exception as exc:  # keep the server alive; never 500-crash the process
            self._send_json({"error": str(exc)}, status=500)


def serve(port: int = 8765) -> None:
    httpd = ThreadingHTTPServer(("127.0.0.1", port), _Handler)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Serve the KB 'related notes' HTTP endpoint (127.0.0.1 only).")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args(argv)
    serve(port=args.port)


if __name__ == "__main__":
    main()
