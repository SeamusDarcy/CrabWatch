"""Tracker model: turns state files into a snapshot. Pure, no Qt."""

from dataclasses import dataclass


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
