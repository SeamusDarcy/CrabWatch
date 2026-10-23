"""Seam 2: install and uninstall against a temp settings file and launcher folder."""

import json
import re
import shlex
from pathlib import Path

import pytest

from agent_tracker.install import install, uninstall

PYTHON = "/opt/tracker/venv/bin/python"
FIXTURES = Path(__file__).parent / "fixtures" / "hooks"
# Every event the recorder is fed in Seam 1, read from the recorded payloads.
EVENTS = sorted({json.loads(f.read_text())["hook_event_name"] for f in FIXTURES.glob("*.json")})

USER_SETTINGS = {
    "model": "opus",
    "hooks": {
        "SessionStart": [{"hooks": [{"type": "command", "command": "mine.sh", "timeout": 5}]}],
        "PostToolUse": [{"matcher": "Edit|Write", "hooks": [{"type": "command", "command": "fmt.sh"}]}],
    },
}


@pytest.fixture
def paths(tmp_path):
    settings = tmp_path / "claude" / "settings.json"
    settings.parent.mkdir()
    settings.write_text(json.dumps(USER_SETTINGS, indent=2))
    return settings, tmp_path / "applications"


def commands(settings, event):
    groups = json.loads(settings.read_text())["hooks"].get(event, [])
    return [h["command"] for g in groups for h in g["hooks"]]


def tracker_hooks(settings, event):
    groups = json.loads(settings.read_text())["hooks"].get(event, [])
    return [h for g in groups for h in g["hooks"] if "agent_tracker.recorder" in h["command"]]


def test_install_adds_async_recorder_hooks_and_keeps_existing_ones(paths):
    settings, apps = paths

    install(settings, apps, PYTHON)

    for event in EVENTS:
        [hook] = tracker_hooks(settings, event)
        assert hook["async"] is True
        assert shlex.split(hook["command"], comments=True) == [PYTHON, "-P", "-m", "agent_tracker.recorder"]
    assert "mine.sh" in commands(settings, "SessionStart")
    assert "fmt.sh" in commands(settings, "PostToolUse")
    assert json.loads(settings.read_text())["model"] == "opus"


def test_install_registers_every_event_the_recorder_handles(paths):
    settings, apps = paths

    install(settings, apps, PYTHON)

    assert len(EVENTS) == 9
    for event in EVENTS:
        assert len(tracker_hooks(settings, event)) == 1, event


def test_install_backs_up_the_original_settings(paths):
    settings, apps = paths
    original = settings.read_text()

    install(settings, apps, PYTHON)

    backups = [p for p in settings.parent.iterdir() if p != settings]
    assert [p.read_text() for p in backups] == [original]


def test_install_adds_app_menu_launcher(paths):
    settings, apps = paths

    install(settings, apps, PYTHON)

    [launcher] = apps.iterdir()
    text = launcher.read_text()
    assert launcher.name == "agent-tracker.desktop"
    assert "Name=Agent Tracker" in text
    assert f'Exec="{PYTHON}" -P -m agent_tracker.app' in text


def test_launcher_shows_the_crab_icon(paths):
    settings, apps = paths

    install(settings, apps, PYTHON)

    [icon] = re.findall(r"^Icon=(.*)$", (apps / "agent-tracker.desktop").read_text(), re.M)
    assert icon.endswith("icon.svg") and Path(icon).is_file()


def test_launcher_offers_a_toggle_view_action_for_a_global_shortcut(paths):
    settings, apps = paths

    install(settings, apps, PYTHON)

    text = (apps / "agent-tracker.desktop").read_text()
    assert "Actions=toggle-view;" in text
    action = text.split("[Desktop Action toggle-view]\n", 1)[1]
    assert "Name=Toggle Compact/Full view" in action
    assert f'Exec="{PYTHON}" -P -m agent_tracker.app --toggle-view' in action


def test_hook_and_launcher_quote_a_python_path_with_spaces(paths):
    settings, apps = paths
    python = "/home/me/My Tools/venv/bin/python"

    install(settings, apps, python)

    [hook] = tracker_hooks(settings, "Stop")
    assert shlex.split(hook["command"], comments=True) == [python, "-P", "-m", "agent_tracker.recorder"]
    assert f'Exec="{python}" -P -m agent_tracker.app' in (apps / "agent-tracker.desktop").read_text()


def test_second_install_changes_nothing(paths):
    settings, apps = paths
    install(settings, apps, PYTHON)
    before = {p: p.read_bytes() for p in [*settings.parent.iterdir(), *apps.iterdir()]}

    install(settings, apps, PYTHON)

    after = {p: p.read_bytes() for p in [*settings.parent.iterdir(), *apps.iterdir()]}
    assert after == before


def test_uninstall_restores_original_settings_and_removes_launcher(paths):
    settings, apps = paths
    install(settings, apps, PYTHON)

    uninstall(settings, apps)

    assert json.loads(settings.read_text()) == USER_SETTINGS
    assert list(apps.iterdir()) == []


def test_uninstall_keeps_changes_made_after_install(paths):
    settings, apps = paths
    install(settings, apps, PYTHON)
    data = json.loads(settings.read_text())
    data["theme"] = "dark"
    settings.write_text(json.dumps(data))

    uninstall(settings, apps)

    assert json.loads(settings.read_text()) == {**USER_SETTINGS, "theme": "dark"}


def test_install_and_uninstall_work_without_existing_settings(tmp_path):
    settings, apps = tmp_path / "settings.json", tmp_path / "apps"

    install(settings, apps, PYTHON)
    assert len(tracker_hooks(settings, "Stop")) == 1

    uninstall(settings, apps)
    assert json.loads(settings.read_text()) == {}
    uninstall(settings, apps)
