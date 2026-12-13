"""User config, stored at ~/.config/scream/config.json (mode 600)."""
from __future__ import annotations

import json
import os
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "scream"
CONFIG_PATH = CONFIG_DIR / "config.json"

DEFAULTS: dict = {
    "groq_key": "",
    "hotkey": "ctrl_l",  # left Control. Or "fn", "alt_r"...; run `scream detect-key` for names.
    "style": "clean",
    "lang": "",  # "" = auto-detect; or e.g. "en", "hi", "es"
    "wake": "Scream",
    "ai_clean": True,
    "hands_free": True,  # double-tap the key to lock recording on
    "trailing_space": True,  # add a space after pasted text so the next sentence follows cleanly
    "sounds": True,
    "auto_update": True,  # check GitHub Releases for new versions
    "sound_volume": 0.12,  # 0.0 to 1.0; keep it low
    "sound_start": "Tink",  # any macOS system sound name, or "none". Preview: `scream sounds`
    "sound_stop": "Pop",
    "custom_style": "Write like a confident founder: short sentences, no fluff.",
    "dictionary": [
        {"from": "claude code", "to": "Claude Code"},
        {"from": "n eight n", "to": "n8n"},
    ],
    "snippets": [
        {"trigger": "my booking link", "text": "You can grab a time that works for you here: https://cal.com/your-link"},
    ],
}


def load() -> dict:
    cfg = json.loads(json.dumps(DEFAULTS))
    if CONFIG_PATH.exists():
        cfg.update(json.loads(CONFIG_PATH.read_text()))
    if os.environ.get("GROQ_API_KEY"):
        cfg["groq_key"] = os.environ["GROQ_API_KEY"]
    return cfg


def save(cfg: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2, ensure_ascii=False))
    CONFIG_PATH.chmod(0o600)  # contains the API key
