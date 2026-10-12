"""Tracker model: turns state files into a snapshot. Pure, no Qt."""

import os
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path, PurePath

from agent_tracker import accessory, settings as settings_module, store

TEST_COMMAND = re.compile(
    r"\b(pytest|jest|vitest|unittest)\b"
    r"|\b(npm|yarn|pnpm|cargo|go|make|mvn|gradle|dotnet)\s+(run\s+)?test\b"
)


# Statuses, as the state files and the UI spell them.
WORKING = "Working"
DONE = "Done"
NEEDS_INPUT = "Needs input"
IDLE = "Idle"
# Alert kinds: due plays sound and animation, silenced only animates.
DUE = "due"
SILENCED = "silenced"
INACTIVE = "inactive"

SUBAGENT_FADE_SECONDS = 5
NEEDS_INPUT_SOUND_SECONDS = 300  # after this a Needs input Alert keeps animating but goes quiet


@dataclass(frozen=True)
class Agent:
    status: str
    activity: str
    description: str = ""
    accessory: str = ""
    agent_id: str | None = None  # None for a Main agent
    alert: str = INACTIVE
    alert_repeat: int = 0  # counts up once per repeat interval; the UI replays the Alert on each change
    seconds_in_status: float = 0
    recent: tuple = ()  # the last few Activities, newest first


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


def short_duration(seconds):
    """Time in Status as the UI shows it, e.g. "45s", "2m", "1h"."""
    for unit, size in (("h", 3600), ("m", 60)):
        if seconds >= size:
            return f"{int(seconds // size)}{unit}"
    return f"{int(seconds)}s"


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
    zellij_session: str | None = None  # where the Session runs, for the jump
    zellij_pane: str | None = None
    pid: int | None = None  # the Session's claude process


def snapshot(states, now, settings=None):
    settings = {**settings_module.DEFAULTS, **(settings or {})}
    in_start_order = sorted(states, key=lambda s: (s["started_at"], s["session_id"]))
    mains = [s for s in in_start_order if s.get("kind") == "main"]
    picks = accessory.for_main_agents([m["folder"] for m in mains], date.fromtimestamp(now))
    return [
        Session(
            session_id=main["session_id"],
            folder=main["folder"],
            main=_agent(main, pick, now, settings),
            subagents=tuple(
                _agent(s, accessory.for_subagent(pick, s["agent_id"]), now, settings) for s in in_start_order
                if s.get("kind") == "subagent" and s["session_id"] == main["session_id"]
                and not _faded(s, now)
            ),
            zellij_session=main.get("zellij_session"),
            zellij_pane=main.get("zellij_pane"),
            pid=main.get("pid"),
        )
        for main, pick in zip(mains, picks)
    ]


def _faded(subagent, now):
    return subagent["status"] == DONE and now - subagent["status_since"] >= SUBAGENT_FADE_SECONDS


def _agent(state, pick, now, settings):
    status = state["status"]
    in_status = now - state["status_since"]
    seconds_in_status = in_status
    if status == DONE and state["kind"] == "main" and in_status >= settings["idle_delay"]:
        status = IDLE
        seconds_in_status = in_status - settings["idle_delay"]
    return Agent(
        status=status,
        activity=state.get("activity", ""),
        description=state.get("description", ""),
        accessory=pick,
        agent_id=state.get("agent_id"),
        alert=_alert(state, status, in_status),
        alert_repeat=int(in_status // settings["alert_interval"]),
        seconds_in_status=seconds_in_status,
        recent=tuple(state.get("recent", ())),
    )


def _alert(state, status, in_status):
    acknowledged = state.get("acknowledged_at")
    if acknowledged is not None and acknowledged >= state["status_since"]:
        return INACTIVE
    if status == NEEDS_INPUT:
        return SILENCED if in_status >= NEEDS_INPUT_SOUND_SECONDS else DUE
    # A finished Subagent celebrates once instead of alerting.
    if status == DONE and state["kind"] == "main":
        return DUE
    return INACTIVE


def load(state_dir, now, is_alive, settings=None):
    """Snapshot of the state folder; Sessions whose process died are deleted from it."""
    states = store.load_all(state_dir)
    dead = {s["session_id"] for s in states if not is_alive(s.get("pid"))}
    for session_id in dead:
        store.remove_session(state_dir, session_id)
    return snapshot([s for s in states if s["session_id"] not in dead], now, settings)


def acknowledge(state_dir, session_id, agent_id, now):
    """The user responded to this Agent (clicked its Row), so its current Alert stops."""
    state = store.read(state_dir, session_id, agent_id)
    if state:
        state["acknowledged_at"] = now
        store.write(state_dir, state)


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


def ancestors(pid):
    """pid, its parent, its grandparent and so on, up to but not including init."""
    while pid and pid > 1:
        yield pid
        try:
            # Field 4 of /proc/<pid>/stat is the parent pid; split after the "(comm)" part.
            stat = Path(f"/proc/{pid}/stat").read_text()
            pid = int(stat.rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            return
