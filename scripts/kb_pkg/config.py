"""Runtime configuration for the knowledge-base index.

Reads optional overrides from scripts/config.local (KEY = "value" lines),
mirroring newpaper_pkg/config.py. All keys have hardcoded defaults.
"""
from pathlib import Path

# scripts/kb_pkg/config.py -> parents[2] == vault root (notebook/)
VAULT_ROOT = Path(__file__).resolve().parents[2]
PAPERS_DIR = VAULT_ROOT / "papers"
NOTES_DIR = VAULT_ROOT / "obsidian"
SCRIPTS_DIR = VAULT_ROOT / "scripts"
INDEX_DIR = SCRIPTS_DIR / "kb_pkg" / "index"

_DEFAULTS = {
    "KB_EMBEDDING_MODEL": "BAAI/bge-large-en-v1.5",
    "KB_RERANKER_MODEL": "",       # empty => disabled
    "KB_DEFAULT_K": "12",
    "KB_DEVICE": "cpu",            # cpu | cuda | cuda:N | auto (auto => library picks GPU if present)
}


def _get(key: str) -> str | None:
    """Return a value for KEY from scripts/config.local, or None."""
    cfg = SCRIPTS_DIR / "config.local"
    if not cfg.exists():
        return None
    for line in cfg.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith(key):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def embedding_model() -> str:
    return _get("KB_EMBEDDING_MODEL") or _DEFAULTS["KB_EMBEDDING_MODEL"]


def reranker_model() -> str | None:
    val = _get("KB_RERANKER_MODEL")
    if val is None:
        val = _DEFAULTS["KB_RERANKER_MODEL"]
    return val or None


def default_k() -> int:
    return int(_get("KB_DEFAULT_K") or _DEFAULTS["KB_DEFAULT_K"])


def device() -> str:
    return _get("KB_DEVICE") or _DEFAULTS["KB_DEVICE"]
