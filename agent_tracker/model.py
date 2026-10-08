"""Tracker model: turns state files into a snapshot. Pure, no Qt."""

import os
import re
from dataclasses import dataclass
from datetime import date
from pathlib import PurePath

from agent_tracker import accessory, store

TEST_COMMAND = re.compile(
    r"\b(pytest|jest|vitest|unittest)\b"
    r"|\b(npm|yarn|pnpm|cargo|go|make|mvn|gradle|dotnet)\s+(run\s+)?test\b"
)


SUBAGENT_FADE_SECONDS = 5


@dataclass(frozen=True)
class Agent:
    status: str
    activity: str
    description: str = ""
    accessory: str = ""
    agent_id: str | None = None  # None for a Main agent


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
    subagents: tuple = ()


def snapshot(states, now):
    in_start_order = sorted(states, key=lambda s: (s["started_at"], s["session_id"]))
    mains = [s for s in in_start_order if s.get("kind") == "main"]
    picks = accessory.for_main_agents([m["folder"] for m in mains], date.fromtimestamp(now))
    return [
        Session(
            main["session_id"],
            main["folder"],
            _agent(main, pick),
            tuple(
                _agent(s, accessory.for_subagent(pick, s["agent_id"])) for s in in_start_order
                if s.get("kind") == "subagent" and s["session_id"] == main["session_id"]
                and not _faded(s, now)
            ),
        )
        for main, pick in zip(mains, picks)
    ]


def _faded(subagent, now):
    return subagent["status"] == "Done" and now - subagent["status_since"] >= SUBAGENT_FADE_SECONDS


def _agent(state, pick):
    return Agent(
        state["status"], state.get("activity", ""), state.get("description", ""),
        pick, state.get("agent_id"),
    )


def load(state_dir, now, is_alive):
    """Snapshot of the state folder; Sessions whose process died are deleted from it."""
    states = store.load_all(state_dir)
    dead = {s["session_id"] for s in states if not is_alive(s.get("pid"))}
    for session_id in dead:
        store.remove_session(state_dir, session_id)
    return snapshot([s for s in states if s["session_id"] not in dead], now)


def process_alive(pid):
    if pid is None:
        return True  # unknown, so keep it
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass  # exists, owned by another user
    return True
