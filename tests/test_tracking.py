"""Seam 1: recorded hook payloads -> hook recorder -> temp state folder -> snapshot."""

import json
import os
import subprocess
import sys
from pathlib import Path

from agent_tracker import recorder
from agent_tracker.model import snapshot
from agent_tracker.store import load_all

FIXTURES = Path(__file__).parent / "fixtures" / "hooks"


def payload(name, **changes):
    data = json.loads((FIXTURES / name).read_text())
    data.update(changes)
    return data


def feed(state_dir, data, now, pid=4242):
    recorder.record(data, state_dir, now=now, pid=pid, env={})


def rows(state_dir, now=1000.0):
    return [(s.folder, s.main.status) for s in snapshot(load_all(state_dir), now)]


def test_session_start_shows_main_agent_as_done(tmp_path):
    feed(tmp_path, payload("01-SessionStart.json"), now=100.0)

    assert rows(tmp_path) == [("demo", "Done")]


def test_prompt_sets_working_and_stop_sets_done(tmp_path):
    feed(tmp_path, payload("01-SessionStart.json"), now=100.0)
    feed(tmp_path, payload("02-UserPromptSubmit.json"), now=101.0)
    assert rows(tmp_path) == [("demo", "Working")]

    feed(tmp_path, payload("11-Stop.json"), now=110.0)
    assert rows(tmp_path) == [("demo", "Done")]


def test_session_end_removes_the_session(tmp_path):
    feed(tmp_path, payload("01-SessionStart.json"), now=100.0)
    feed(tmp_path, payload("12-SessionEnd.json"), now=120.0)

    assert rows(tmp_path) == []


def test_sessions_are_listed_in_start_order(tmp_path):
    feed(tmp_path, payload("01-SessionStart.json", session_id="b", cwd="/w/second"), now=200.0)
    feed(tmp_path, payload("01-SessionStart.json", session_id="a", cwd="/w/first"), now=100.0)
    feed(tmp_path, payload("02-UserPromptSubmit.json", session_id="a", cwd="/w/first"), now=300.0)

    assert rows(tmp_path) == [("first", "Working"), ("second", "Done")]


def test_event_before_session_start_still_creates_the_row(tmp_path):
    feed(tmp_path, payload("02-UserPromptSubmit.json"), now=100.0)

    assert rows(tmp_path) == [("demo", "Working")]


def run_hook(state_dir, stdin):
    env = {**os.environ, "AGENT_TRACKER_STATE_DIR": str(state_dir)}
    return subprocess.run(
        [sys.executable, "-P", "-m", "agent_tracker.recorder"],
        input=stdin, env=env, capture_output=True, text=True, timeout=10,
    )


def test_hook_command_records_payload_from_stdin(tmp_path):
    result = run_hook(tmp_path, (FIXTURES / "01-SessionStart.json").read_text())

    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")
    assert rows(tmp_path) == [("demo", "Done")]


def test_hook_command_never_fails_on_bad_input(tmp_path):
    for stdin in ["", "not json", "{}", '{"hook_event_name": "Stop"}']:
        result = run_hook(tmp_path, stdin)
        assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_hook_command_never_fails_when_state_folder_is_unwritable(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("")

    result = run_hook(blocker / "state", (FIXTURES / "01-SessionStart.json").read_text())

    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")

