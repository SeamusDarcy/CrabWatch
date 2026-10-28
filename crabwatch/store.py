"""State store: one JSON file per Agent, written atomically."""

import json
import os
import shutil
import tempfile
from pathlib import Path


def default_dir():
    if override := os.environ.get("CRABWATCH_STATE_DIR"):
        return Path(override)
    cache = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(cache) / "crabwatch"


def _path(state_dir, session_id, agent_id=None):
    name = session_id if agent_id is None else f"{session_id}.{agent_id}"
    return Path(state_dir) / f"{name}.json"


def read(state_dir, session_id, agent_id=None):
    try:
        return json.loads(_path(state_dir, session_id, agent_id).read_text())
    except (OSError, ValueError):
        return None


def write(state_dir, state):
    write_json(_path(state_dir, state["session_id"], state.get("agent_id")), state)


def write_json(path, data):
    """Write atomically: to a temp file, then rename over the target."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".", suffix=".tmp")
    with os.fdopen(fd, "w") as f:
        json.dump(data, f)
    os.replace(tmp, path)


def write_text(path, text):
    """Replace a file's text atomically, keeping its permissions; a symlink keeps pointing at the same file."""
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".", suffix=".tmp")
    with os.fdopen(fd, "w") as f:
        f.write(text)
    if path.exists():
        shutil.copymode(path, tmp)
    os.replace(tmp, path)


def remove_session(state_dir, session_id):
    for path in Path(state_dir).glob(f"{session_id}*.json"):
        path.unlink(missing_ok=True)


def load_all(state_dir):
    states = []
    for path in Path(state_dir).glob("*.json"):
        try:
            states.append(json.loads(path.read_text()))
        except (OSError, ValueError):
            pass  # removed or half-written by a racing hook
    return states
