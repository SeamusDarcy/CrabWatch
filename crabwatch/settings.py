"""Settings kept between launches, in one JSON file. Missing keys fall back to DEFAULTS."""

import json
import os
from pathlib import Path

from crabwatch import store

DEFAULTS = {
    "idle_delay": 300,  # seconds a Main agent stays Done before it becomes Idle
    "alert_interval": 8,  # seconds between repeats of an Alert
    "muted": False,
    "view": "full",  # Pinned mode's view: "full" or "compact"
    "pin_screen": "",  # screen connector name, e.g. DP-1; the primary screen when it is unplugged or empty
    "pin_corner": "top-left",
    "mode": "pinned",  # "pinned" or "dock"
    "dock_screen": "",  # never the primary screen; another one when it is unplugged or empty
    "dock_size": "medium",  # "small", "medium" or "large"
    "media_bar": True,
    "theme": "dark",  # "dark", "retro" or "retro-dark"
    "retro_font": "",  # a font file to use in place of W95FA in the Retro themes; set by hand
    "retro_font_size": 16,  # pixel size of the Retro font
}


def default_path():
    config = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(config) / "crabwatch" / "settings.json"


def load(path):
    try:
        saved = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        saved = {}
    loaded = {**DEFAULTS, **(saved if isinstance(saved, dict) else {})}
    if loaded["mode"] == "window":  # Window mode was replaced by Dock mode
        loaded["mode"] = "dock"
    if loaded["theme"] not in ("dark", "retro", "retro-dark"):
        loaded["theme"] = "dark"
    return loaded


def save(path, settings):
    store.write_json(Path(path), settings)
