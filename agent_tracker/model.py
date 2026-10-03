"""Tracker model: turns state files into a snapshot. Pure, no Qt."""

import os
from dataclasses import dataclass

from agent_tracker import store


@dataclass(frozen=True)
class Agent:
    status: str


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
    return [Session(s["session_id"], s["folder"], Agent(s["status"])) for s in mains]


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
