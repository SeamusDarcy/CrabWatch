"""Tracker model: turns state files into a snapshot. Pure, no Qt."""

import re
from dataclasses import dataclass
from pathlib import PurePath

TEST_COMMAND = re.compile(
    r"\b(pytest|jest|vitest|unittest)\b"
    r"|\b(npm|yarn|pnpm|cargo|go|make|mvn|gradle|dotnet)\s+(run\s+)?test\b"
)


@dataclass(frozen=True)
class Agent:
    status: str
    activity: str


def activity(tool_name, tool_input):
    """A few plain words describing a tool event."""
    if tool_name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        path = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
        return f"editing {PurePath(path).name}"
    if tool_name == "Read":
        return f"reading {PurePath(tool_input.get('file_path', '')).name}"
    if tool_name in ("Grep", "Glob"):
        return "searching"
    if tool_name == "Bash":
        return _command_activity(tool_input.get("command", ""))
    if tool_name in ("WebFetch", "WebSearch"):
        return "browsing"
    if tool_name in ("Agent", "Task"):
        return "delegating"
    return tool_name.lower()


def _command_activity(command):
    if TEST_COMMAND.search(command):
        return "running tests"
    # Skip leading VAR=value assignments to reach the program name.
    words = [w for w in command.split() if "=" not in w] or [""]
    return f"running {PurePath(words[0]).name}".strip()


@dataclass(frozen=True)
class Session:
    session_id: str
    folder: str
    main: Agent


def snapshot(states, now):
    mains = sorted(
        (s for s in states if s.get("kind") == "main"),
        key=lambda s: (s["started_at"], s["session_id"]),
    )
    return [Session(s["session_id"], s["folder"], Agent(s["status"], s.get("activity", ""))) for s in mains]
