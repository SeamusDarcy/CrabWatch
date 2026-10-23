"""Add or remove the Tracker's Claude Code hooks and app-menu launcher."""

import json
import shlex
import shutil
import sys
from pathlib import Path

EVENTS = [
    "SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "Notification",
    "SubagentStart", "SubagentStop", "Stop", "SessionEnd",
]
MARKER = "# agent-tracker"
LAUNCHER = "agent-tracker.desktop"


def install(settings_path, apps_dir, python):
    settings_path = Path(settings_path)
    settings = _load(settings_path)
    hooks = settings.setdefault("hooks", {})
    # -P keeps the hook's cwd (any repo) off sys.path, so a local agent_tracker/ can't shadow ours.
    command = f"{shlex.quote(python)} -P -m agent_tracker.recorder {MARKER}"
    for event in EVENTS:
        groups = [g for g in hooks.get(event, []) if not _is_ours(g)]
        groups.append({"hooks": [{"type": "command", "command": command, "async": True}]})
        hooks[event] = groups
    backup = settings_path.with_name(settings_path.name + ".agent-tracker-backup")
    if settings_path.exists() and not backup.exists():
        shutil.copy2(settings_path, backup)
    _save(settings_path, settings)

    app = f"{_desktop_quote(python)} -P -m agent_tracker.app"
    # Plasma lets the user bind a global shortcut to a launcher action in System Settings > Shortcuts.
    launcher = (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Agent Tracker\n"
        "Comment=See every Claude Code agent at a glance\n"
        f"Exec={app}\n"
        f"Icon={Path(__file__).parent / 'icon.svg'}\n"
        "Categories=Development;\n"
        "StartupWMClass=agent-tracker\n"
        "Actions=toggle-view;\n"
        "\n"
        "[Desktop Action toggle-view]\n"
        "Name=Toggle Compact/Full view\n"
        f"Exec={app} --toggle-view\n"
    )
    _write_if_changed(Path(apps_dir) / LAUNCHER, launcher)


def uninstall(settings_path, apps_dir):
    settings_path = Path(settings_path)
    settings = _load(settings_path)
    hooks = settings.get("hooks", {})
    for event in list(hooks):
        hooks[event] = [g for g in hooks[event] if not _is_ours(g)]
        if not hooks[event]:
            del hooks[event]
    if not hooks:
        settings.pop("hooks", None)
    if settings_path.exists():
        _save(settings_path, settings)
    (Path(apps_dir) / LAUNCHER).unlink(missing_ok=True)


def _desktop_quote(arg):
    """Quote one Exec argument per the Desktop Entry spec."""
    arg = arg.replace("\\", "\\\\\\\\")
    for char in '"`$':
        arg = arg.replace(char, "\\" + char)
    return f'"{arg}"'


def _is_ours(group):
    return any(MARKER in h.get("command", "") for h in group.get("hooks", []))


def _load(path):
    return json.loads(path.read_text()) if path.exists() else {}


def _save(path, settings):
    _write_if_changed(path, json.dumps(settings, indent=2, ensure_ascii=False) + "\n")


def _write_if_changed(path, text):
    if path.exists() and path.read_text() == text:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def main():
    settings = Path.home() / ".claude" / "settings.json"
    apps = Path.home() / ".local" / "share" / "applications"
    if sys.argv[1:] == ["--uninstall"]:
        uninstall(settings, apps)
    else:
        install(settings, apps, sys.executable)


if __name__ == "__main__":
    main()
