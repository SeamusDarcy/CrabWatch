"""Seam 1: recorded hook payloads -> hook recorder -> temp state folder -> snapshot."""

import json
import os
import subprocess
import sys
from pathlib import Path

from agent_tracker import recorder
from agent_tracker import model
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


def live_rows(state_dir, alive_pids, now=1000.0):
    sessions = model.load(state_dir, now, is_alive=lambda pid: pid in alive_pids)
    return [(s.folder, s.main.status) for s in sessions]


def test_session_whose_process_died_disappears_for_good(tmp_path):
    feed(tmp_path, payload("01-SessionStart.json", session_id="a", cwd="/w/alive"), now=100.0, pid=1)
    feed(tmp_path, payload("01-SessionStart.json", session_id="b", cwd="/w/killed"), now=200.0, pid=2)

    assert live_rows(tmp_path, alive_pids={1}) == [("alive", "Done")]
    # Its state files are gone, so the Session stays gone even if the pid comes back.
    assert live_rows(tmp_path, alive_pids={1, 2}) == [("alive", "Done")]


def test_late_event_after_session_end_does_not_leave_a_stale_row(tmp_path):
    feed(tmp_path, payload("01-SessionStart.json"), now=100.0, pid=7)
    feed(tmp_path, payload("12-SessionEnd.json"), now=120.0, pid=7)
    feed(tmp_path, payload("11-Stop.json"), now=121.0, pid=7)  # async hook arriving late

    assert live_rows(tmp_path, alive_pids=set()) == []


def test_fresh_tracker_rebuilds_running_sessions_from_state_files(tmp_path):
    feed(tmp_path, payload("01-SessionStart.json", session_id="a", cwd="/w/first"), now=100.0, pid=1)
    feed(tmp_path, payload("01-SessionStart.json", session_id="b", cwd="/w/second"), now=200.0, pid=2)
    feed(tmp_path, payload("02-UserPromptSubmit.json", session_id="b", cwd="/w/second"), now=300.0, pid=2)

    # Nothing is carried over between calls; each one reads only the folder.
    assert live_rows(tmp_path, alive_pids={1, 2}) == [("first", "Done"), ("second", "Working")]


def test_process_alive_check_tells_running_from_exited():
    child = subprocess.Popen([sys.executable, "-c", "pass"])
    child.wait()

    assert model.process_alive(os.getpid())
    assert not model.process_alive(child.pid)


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

