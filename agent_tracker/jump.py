"""Jump to Session: raise Konsole and focus the Session's zellij pane. Every failure is ignored."""

import subprocess
import threading
from pathlib import Path

TIMEOUT_SECONDS = 2
RAISE_SCRIPT = Path(__file__).parent / "raise_konsole.js"
SCRIPT_NAME = "agent_tracker_raise_konsole"


def jump(zellij_session, zellij_pane):
    """Runs in the background so a slow or hung command never blocks the UI."""
    threading.Thread(target=_jump, args=(zellij_session, zellij_pane), daemon=True).start()


def _jump(zellij_session, zellij_pane):
    _raise_konsole()
    if zellij_session and zellij_pane:
        # Needs zellij >= 0.44.1; older versions reject the action, which is fine.
        _run("zellij", "--session", zellij_session, "action", "focus-pane-id", f"terminal_{zellij_pane}")


def _raise_konsole():
    kwin = ("qdbus-qt6", "org.kde.KWin", "/Scripting")
    _run(*kwin, "org.kde.kwin.Scripting.unloadScript", SCRIPT_NAME)  # a name stays taken while loaded
    script_id = _run(*kwin, "org.kde.kwin.Scripting.loadScript", str(RAISE_SCRIPT), SCRIPT_NAME)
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
