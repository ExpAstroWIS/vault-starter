# kb_pkg

A local retrieval-augmented knowledge base over the vault's papers and notes.
It chunks and embeds `papers/*.pdf` and `obsidian/**/*.md`, stores the vectors
in a local LanceDB table, and exposes search over MCP so Claude Code can answer
research questions with exact quotes and page citations instead of relying on
memory.

## Setup

```bash
cd scripts
pip install -r kb_pkg/requirements.txt
python -m kb_pkg.index          # first build: extracts, chunks, embeds everything
```

Re-run `python -m kb_pkg.index` any time to pick up new/changed papers or
notes — it's incremental, keyed off a manifest, and only re-embeds what
changed. Pass `--rebuild` to force a full rebuild (e.g. after switching the
embedding model).

## GPU (recommended)

Embedding runs on your GPU automatically when a CUDA-enabled `torch` is
installed and usable. The plain `pip install` above can pull a `torch` built
for a newer CUDA than your NVIDIA driver supports — the symptom is that a
build run pegs the CPU while the GPU stays idle, and:

```bash
python -c "import torch; print(torch.cuda.is_available())"   # prints False
```

Fix it by installing a `torch` matching your driver's CUDA version. For a
driver that supports CUDA 12.x (check `nvidia-smi`):

```bash
pip install --force-reinstall torch --index-url https://download.pytorch.org/whl/cu121
python -c "import torch; print(torch.cuda.is_available())"   # must print True
```

It still works without a CUDA `torch`, just far slower (bge-large on CPU turns
a tens-of-minutes build into hours).

## Querying

The index is served over MCP as the `notebook-kb` server (registered in
`.mcp.json`). In Claude Code, use its `search_notebook` and `get_neighbors`
tools rather than answering from memory — see `AGENTS.md` at the vault root
for the usage convention.

## Configuration

Optional overrides live in `scripts/config.local` (`KEY = "value"` lines,
git-ignored, same file newpaper_pkg uses for its API key):

- `KB_EMBEDDING_MODEL` — default `BAAI/bge-large-en-v1.5`.
- `KB_RERANKER_MODEL` — default disabled (empty string).
- `KB_DEFAULT_K` — default `12`.

## Privacy

`scripts/kb_pkg/index/` (the LanceDB store + manifest) is git-ignored and
local-only — it contains embedded text from personal notes and unpublished
research, so it never leaves this machine.
