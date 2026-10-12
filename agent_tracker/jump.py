"""Jump to Session: raise Konsole and focus the Session's zellij pane. Every failure is ignored."""

import json
import subprocess
import tempfile
import threading
from pathlib import Path

from agent_tracker.model import ancestors

TIMEOUT_SECONDS = 2
RAISE_SCRIPT = Path(__file__).parent / "raise_konsole.js"
SCRIPT_NAME = "agent_tracker_raise_konsole"


def to_session(pid, zellij_session, zellij_pane):
    """Runs in the background so a slow or hung command never blocks the UI."""
    threading.Thread(target=_raise_and_focus, args=(pid, zellij_session, zellij_pane), daemon=True).start()


def _raise_and_focus(pid, zellij_session, zellij_pane):
    _raise_konsole(list(ancestors(pid)))
    if zellij_session and zellij_pane:
        # Needs zellij >= 0.44.1; older versions reject the action, which is fine.
        _run("zellij", "--session", zellij_session, "action", "focus-pane-id", f"terminal_{zellij_pane}")


def _raise_konsole(host_pids):
    """Raise the Konsole window whose process hosts the Session, else any Konsole window."""
    script = RAISE_SCRIPT.read_text().replace("HOST_PIDS = []", f"HOST_PIDS = {json.dumps(host_pids)}")
    with tempfile.NamedTemporaryFile("w", suffix=".js") as file:
        file.write(script)
        file.flush()
        kwin = ("qdbus-qt6", "org.kde.KWin", "/Scripting")
        _run(*kwin, "org.kde.kwin.Scripting.unloadScript", SCRIPT_NAME)  # a name stays taken while loaded
        script_id = _run(*kwin, "org.kde.kwin.Scripting.loadScript", file.name, SCRIPT_NAME)
        if script_id.isdigit():
            _run("qdbus-qt6", "org.kde.KWin", f"/Scripting/Script{script_id}", "org.kde.kwin.Script.run")
        _run(*kwin, "org.kde.kwin.Scripting.unloadScript", SCRIPT_NAME)


def _run(*args):
    """Stdout of the command, or "" if it is missing, fails or hangs."""
    try:
        done = subprocess.run(args, capture_output=True, text=True, timeout=TIMEOUT_SECONDS)
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""
