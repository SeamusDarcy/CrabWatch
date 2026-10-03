"""Hook recorder: Claude Code runs this as an async command hook, payload on stdin."""

import json
import os
import sys
import time
from pathlib import Path

from agent_tracker import store
from agent_tracker.model import activity

WORKING = "Working"
DONE = "Done"
NEEDS_INPUT = "Needs input"
WAITING_ON_USER = {
    "permission_prompt", "agent_needs_input", "elicitation_dialog", "elicitation_url_dialog",
}


def record(payload, state_dir, now, pid, env):
    event = payload["hook_event_name"]
    session_id = payload["session_id"]
    if event == "SessionEnd":
        store.remove_session(state_dir, session_id)
        return
    state = _agent_state(payload, state_dir, now, pid, env)
    if event == "UserPromptSubmit":
        _set_status(state, WORKING, now)
        # A finished background Subagent comes back as a prompt; that is not the user.
        if not payload.get("prompt", "").startswith("<task-notification>"):
            state["acknowledged_at"] = now
    elif event in ("PreToolUse", "PostToolUse"):
        _set_status(state, WORKING, now)
        state["activity"] = activity(payload["tool_name"], payload.get("tool_input") or {})
    elif event == "Notification":
        if payload.get("notification_type") in WAITING_ON_USER:
            _set_status(state, NEEDS_INPUT, now)
    elif event == "Stop":
        _set_status(state, DONE, now)
    store.write(state_dir, state)


def _set_status(state, status, now):
    if state["status"] != status:
        state["status"] = status
        state["status_since"] = now


def _agent_state(payload, state_dir, now, pid, env):
    """The Agent the event belongs to: the Subagent named by agent_id, else the Main agent."""
    session_id = payload["session_id"]
    agent_id = payload.get("agent_id")
    # Created on any event, since async hooks can arrive out of order.
    return store.read(state_dir, session_id, agent_id) or {
        "session_id": session_id,
        "agent_id": agent_id,
        "kind": "main" if agent_id is None else "subagent",
        "folder": Path(payload.get("cwd", "")).name,
        "started_at": now,
        "pid": pid,
        "zellij_session": env.get("ZELLIJ_SESSION_NAME"),
        "zellij_pane": env.get("ZELLIJ_PANE_ID"),
        "status": DONE,
        "status_since": now,
        "acknowledged_at": None,
        "activity": "",
    }


def claude_pid():
    """The nearest ancestor process named `claude`, else the parent."""
    pid = os.getppid()
    while pid > 1:
        try:
            if Path(f"/proc/{pid}/comm").read_text().strip() == "claude":
                return pid
            # Field 4 of /proc/<pid>/stat is the parent pid; split after the "(comm)" part.
            stat = Path(f"/proc/{pid}/stat").read_text()
            pid = int(stat.rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            break
    return os.getppid()


def main():
    try:
        payload = json.load(sys.stdin)
        record(payload, store.default_dir(), time.time(), claude_pid(), os.environ)
    except Exception:
        pass  # a hook must never break Claude Code


if __name__ == "__main__":
    main()
