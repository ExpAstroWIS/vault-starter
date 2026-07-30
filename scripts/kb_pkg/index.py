"""Incremental builder for the knowledge-base index."""
import argparse
import hashlib
from pathlib import Path

from . import chunk, config, extract
from .embed import Embedder
from .store import Store


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _discover(papers_dir: Path, notes_dir: Path) -> dict[str, tuple[str, Path]]:
    """Map source_id -> (source_type, path) for every corpus file."""
    found: dict[str, tuple[str, Path]] = {}
    if papers_dir.exists():
        for p in sorted(papers_dir.glob("*.pdf")):
            found[p.stem] = ("paper", p)
    if notes_dir.exists():
        for p in sorted(notes_dir.rglob("*.md")):
            rel = p.relative_to(notes_dir).as_posix()
            found[rel] = ("note", p)
    return found


def _chunks_for(source_id: str, source_type: str, path: Path):
    if source_type == "paper":
        return chunk.chunk_paper(source_id, extract.extract_pdf(path))
    return chunk.chunk_note(source_id, source_id, extract.read_note(path))


def build(papers_dir, notes_dir, store, embedder, *, rebuild=False, progress: bool = False) -> dict:
    manifest = {} if rebuild else store.read_manifest()
    if rebuild:
        store.purge(list(store.read_manifest().keys()))
    found = _discover(Path(papers_dir), Path(notes_dir))

    bar = None
    if progress:
        try:
            from tqdm import tqdm
            bar = tqdm(total=len(found), desc="indexing", unit="file")
        except ImportError:
            bar = None

    indexed = skipped = 0
    total_chunks = 0
    new_manifest: dict[str, str] = {}
    try:
        for source_id, (source_type, path) in found.items():
            h = file_hash(path)
            new_manifest[source_id] = h
            if manifest.get(source_id) == h:
                skipped += 1
            else:
                chunks = _chunks_for(source_id, source_type, path)
                if chunks:
                    vectors = embedder.embed_passages([c.text for c in chunks])
                    store.upsert(chunks, vectors)
                    indexed += 1
                    total_chunks += len(chunks)
            if bar is not None:
                bar.update(1)
                bar.set_postfix(indexed=indexed, skipped=skipped, chunks=total_chunks)
    finally:
        if bar is not None:
            bar.close()

    deleted = [sid for sid in manifest if sid not in found]
    if deleted:
        store.purge(deleted)
    store.write_manifest(new_manifest)
    return {"indexed": indexed, "skipped": skipped, "purged": len(deleted)}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Build/refresh the notebook KB index.")
    ap.add_argument("--rebuild", action="store_true", help="Full rebuild from scratch.")
    ap.add_argument("--device", default="auto",
                    help="Torch device for embedding: auto (default, GPU if present) | cpu | cuda | cuda:N.")
    args = ap.parse_args(argv)
    store = Store(config.INDEX_DIR)
    embedder = Embedder(device=args.device)
    stats = build(config.PAPERS_DIR, config.NOTES_DIR, store, embedder, rebuild=args.rebuild, progress=True)
    print(f"indexed={stats['indexed']} skipped={stats['skipped']} purged={stats['purged']}")


if __name__ == "__main__":
    main()
