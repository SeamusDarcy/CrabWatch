"""Settings kept between launches, in one JSON file. Missing keys fall back to DEFAULTS."""

import json
import os
from pathlib import Path

from agent_tracker import store

DEFAULTS = {
    "idle_delay": 300,  # seconds a Main agent stays Done before it becomes Idle
    "alert_interval": 8,  # seconds between repeats of an Alert
    "muted": False,
    "view": "full",  # Pinned mode's view: "full" or "compact"
    "pin_screen": "DP-6",  # screen connector name; the primary screen when it is unplugged or empty
    "pin_corner": "top-left",
    "mode": "pinned",  # "pinned" or "window"
    "window_width": 960,  # Window mode's size and screen, as last left
    "window_height": 640,
    "window_screen": "",  # empty means the primary screen
    "media_bar": True,
}


def default_path():
    config = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(config) / "agent-tracker" / "settings.json"


def load(path):
    try:
        saved = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        saved = {}
    return {**DEFAULTS, **(saved if isinstance(saved, dict) else {})}


def save(path, settings):
    store.write_json(Path(path), settings)
