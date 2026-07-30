"""Per-user personalization, read from vault.config.yaml at the vault root.

The file is flat YAML written by the /setup skill (template vaults) or by
hand (this vault). Only `key: value` scalars and inline `[a, b]` lists are
supported — no nesting, so no PyYAML dependency.
"""
from pathlib import Path

VAULT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = VAULT_ROOT / "vault.config.yaml"


def _unquote(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def load() -> dict:
    if not CONFIG_PATH.exists():
        return {}
    out = {}
    for raw in CONFIG_PATH.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, val = line.split(":", 1)
        key, val = key.strip(), val.strip()
        if val.startswith("[") and val.endswith("]"):
            out[key] = [_unquote(v) for v in val[1:-1].split(",") if _unquote(v)]
        else:
            out[key] = _unquote(val)
    return out


def author_surname() -> str:
    return load().get("author_surname", "")


def orcid() -> str:
    return load().get("orcid", "")


def creator() -> str:
    return load().get("creator", "")


def topic_queries() -> list[str]:
    """Standing ADS topic queries for the arXiv digest (inline list).

    Empty list when the key is absent or not an inline list — callers fall
    back to their built-in defaults.
    """
    v = load().get("topic_queries", [])
    return v if isinstance(v, list) else []
