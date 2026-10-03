"""Tracker model: turns state files into a snapshot. Pure, no Qt."""

from dataclasses import dataclass
from datetime import date

from agent_tracker import accessory


@dataclass(frozen=True)
class Agent:
    status: str
    accessory: str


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
    picks = accessory.for_main_agents([s["folder"] for s in mains], date.fromtimestamp(now))
    return [
        Session(s["session_id"], s["folder"], Agent(s["status"], pick))
        for s, pick in zip(mains, picks)
    ]
