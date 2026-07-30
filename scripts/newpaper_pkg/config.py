# scripts/newpaper_pkg/config.py
"""Runtime configuration: paths, ADS token, ezproxy host."""
import os
from pathlib import Path

EZPROXY_HOST = "ezproxy.example.edu"

# scripts/newpaper_pkg/config.py -> parents[2] == vault root (notebook/)
VAULT_ROOT = Path(__file__).resolve().parents[2]
NOTES_DIR = VAULT_ROOT / "obsidian"
PAPERS_DIR = VAULT_ROOT / "papers"
SCRIPTS_DIR = VAULT_ROOT / "scripts"


def downloads_dir() -> Path:
    return Path(os.environ.get("NEWPAPER_DOWNLOADS", Path.home() / "Downloads"))


def ads_token() -> str:
    """Return the ADS API token from env or scripts/config.local (KEY=VALUE lines)."""
    token = os.environ.get("ADS_DEV_KEY")
    if token:
        return token.strip()
    cfg = SCRIPTS_DIR / "config.local"
    if cfg.exists():
        for line in cfg.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("ADS_DEV_KEY"):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError(
        "No ADS token. Set ADS_DEV_KEY env var or add it to scripts/config.local "
        "(get a token at https://ui.adsabs.harvard.edu/user/settings/token)."
    )
