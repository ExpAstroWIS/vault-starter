"""Persist the last maintenance-run timestamp (gitignored state file)."""
import json

from newpaper_pkg import config

STATE_PATH = config.VAULT_ROOT / ".claude" / "maintenance-state.json"


def load_last_run() -> str | None:
    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError, OSError):
        return None
    val = data.get("last_run")
    return val if isinstance(val, str) else None


def save_last_run(iso: str) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps({"last_run": iso}, indent=2) + "\n",
                          encoding="utf-8")
