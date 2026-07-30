"""MCP server exposing notebook retrieval to Claude Code (stdio)."""
from mcp.server.fastmcp import FastMCP

from . import search as search_mod

mcp = FastMCP("notebook-kb")

_searcher = None  # lazily built; injectable in tests


def _get_searcher():
    global _searcher
    if _searcher is None:
        _searcher = search_mod.build_default()
    return _searcher


def _page_label(page_start, page_end):
    if page_start is None:
        return None
    if page_end is None or page_end == page_start:
        return f"p.{page_start}"
    return f"pp.{page_start}–{page_end}"


def _format_hit(hit: dict) -> dict:
    if hit["source_type"] == "paper":
        author = hit.get("author") or "?"
        title = hit.get("title") or hit["source_id"]
        source = f"{author}: {title}"
    else:
        source = hit.get("note_path") or hit["source_id"]
    return {
        "text": hit["text"],
        "source": source,
        "page": _page_label(hit.get("page_start"), hit.get("page_end")),
        "section": hit.get("section"),
        "source_id": hit["source_id"],
        "score": hit.get("score"),
    }


@mcp.tool()
def search_notebook(query: str, k: int | None = None,
                    source_type: str | None = None,
                    author: str | None = None) -> list[dict]:
    """Search the research vault (paper PDFs + notes) for passages relevant to
    a query. Returns ranked passages with citation metadata. Filter with
    source_type='paper'|'note' or author='<surname>'. Cite each claim as
    'source, page'."""
    hits = _get_searcher().search(query, k=k, source_type=source_type, author=author)
    return [_format_hit(h) for h in hits]


@mcp.tool()
def get_neighbors(source_id: str, ordinal: int = 0, radius: int = 1) -> list[dict]:
    """Return passages adjacent to a given chunk (same source_id) for more
    surrounding context. Use the source_id and neighboring ordinals from a
    prior search_notebook result."""
    hits = _get_searcher().get_neighbors(source_id, ordinal, radius=radius)
    return [_format_hit(h) for h in hits]


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
