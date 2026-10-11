"""Seam 1: recorded hook payloads -> hook recorder -> temp state folder -> snapshot."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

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


def rows(state_dir, now=350.0):  # before a Done Main agent turns Idle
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


def test_session_remembers_where_it_runs_in_zellij(tmp_path):
    env = {"ZELLIJ_SESSION_NAME": "quiet-tomato", "ZELLIJ_PANE_ID": "2"}
    recorder.record(payload("01-SessionStart.json"), tmp_path, now=100.0, pid=4242, env=env)

    [session] = snapshot(load_all(tmp_path), 101.0)
    assert (session.zellij_session, session.zellij_pane) == ("quiet-tomato", "2")


def test_session_outside_zellij_has_no_zellij_ids(tmp_path):
    feed(tmp_path, payload("01-SessionStart.json"), now=100.0)

    [session] = snapshot(load_all(tmp_path), 101.0)
    assert (session.zellij_session, session.zellij_pane) == (None, None)


def test_event_before_session_start_still_creates_the_row(tmp_path):
    feed(tmp_path, payload("02-UserPromptSubmit.json"), now=100.0)

    assert rows(tmp_path) == [("demo", "Working")]


def test_snapshot_tells_how_long_an_agent_has_been_in_its_status(tmp_path):
    feed(tmp_path, payload("02-UserPromptSubmit.json"), now=100.0)
    feed(tmp_path, tool_event("Grep", {"pattern": "x"}), now=130.0)  # still Working: the clock keeps running
    feed(tmp_path, payload("13-Notification.json", notification_type="permission_prompt"), now=200.0)

    [session] = snapshot(load_all(tmp_path), 320.0)
    assert (session.main.status, session.main.seconds_in_status) == ("Needs input", 120.0)


def test_idle_time_counts_from_when_the_agent_fell_asleep(tmp_path):
    feed(tmp_path, payload("02-UserPromptSubmit.json"), now=100.0)
    feed(tmp_path, payload("11-Stop.json"), now=200.0)

    [session] = snapshot(load_all(tmp_path), 200.0 + 300 + 90)
    assert (session.main.status, session.main.seconds_in_status) == ("Idle", 90.0)


def test_recent_activities_newest_first_without_repeats(tmp_path):
    for i, (fixture, tool, path) in enumerate([
        ("03-PreToolUse.json", "Read", "/w/a.py"),
        ("05-PostToolUse.json", "Read", "/w/a.py"),  # the same tool call finishing
        ("03-PreToolUse.json", "Edit", "/w/a.py"),
        ("03-PreToolUse.json", "Edit", "/w/b.py"),
        ("03-PreToolUse.json", "Read", "/w/c.py"),
        ("03-PreToolUse.json", "Read", "/w/d.py"),
        ("03-PreToolUse.json", "Read", "/w/e.py"),
    ]):
        feed(tmp_path, tool_event(tool, {"file_path": path}, fixture=fixture), now=100.0 + i)

    [session] = snapshot(load_all(tmp_path), 120.0)
    assert session.main.recent == ("reading e.py", "reading d.py", "reading c.py", "editing b.py", "editing a.py")


def test_subagent_activities_stay_with_the_subagent(tmp_path):
    feed(tmp_path, payload("02-UserPromptSubmit.json"), now=100.0)
    feed(tmp_path, payload("04-SubagentStart.json"), now=101.0)
    agent_id = payload("04-SubagentStart.json")["agent_id"]
    feed(tmp_path, tool_event("Grep", {}, agent_id=agent_id), now=102.0)

    [session] = snapshot(load_all(tmp_path), 103.0)
    assert session.main.recent == ()
    assert session.subagents[0].recent == ("searching",)


def test_time_in_status_is_shown_in_short_words():
    assert [model.short_duration(s) for s in (0, 59, 60, 150, 3599, 3600, 7300)] == [
        "0s", "59s", "1m", "2m", "59m", "1h", "2h",
    ]


def activity_rows(state_dir, now=350.0):  # before a Done Main agent turns Idle
    return [(s.folder, s.main.status, s.main.activity) for s in snapshot(load_all(state_dir), now)]


def tool_event(tool_name, tool_input, fixture="03-PreToolUse.json", **changes):
    return payload(fixture, tool_name=tool_name, tool_input=tool_input, **changes)


def test_tool_event_sets_working_with_activity(tmp_path):
    feed(tmp_path, payload("01-SessionStart.json"), now=100.0)
    feed(tmp_path, tool_event("Edit", {"file_path": "/home/user/Projects/demo/src/auth.py"}), now=101.0)

    assert activity_rows(tmp_path) == [("demo", "Working", "editing auth.py")]


@pytest.mark.parametrize("tool_name, tool_input, expected", [
    ("Write", {"file_path": "/w/notes/todo.md"}, "editing todo.md"),
    ("MultiEdit", {"file_path": "/w/app.py"}, "editing app.py"),
    ("NotebookEdit", {"notebook_path": "/w/plot.ipynb"}, "editing plot.ipynb"),
    ("Read", {"file_path": "/w/spec.md"}, "reading spec.md"),
    ("Grep", {"pattern": "def main"}, "searching"),
    ("Glob", {"pattern": "**/*.py"}, "searching"),
    ("Bash", {"command": "venv/bin/pytest -q tests"}, "running tests"),
    ("Bash", {"command": "npm test"}, "running tests"),
    ("Bash", {"command": "cargo test --all"}, "running tests"),
    ("Bash", {"command": "git status --short"}, "running git"),
    ("Bash", {"command": "/usr/bin/ls -la"}, "running ls"),
    ("WebFetch", {"url": "https://example.com"}, "browsing"),
    ("WebSearch", {"query": "zellij cli"}, "browsing"),
    ("Agent", {"description": "Count files here"}, "delegating"),
    ("Task", {"description": "Count files here"}, "delegating"),
    ("TodoWrite", {"todos": []}, "todowrite"),
    ("mcp__github__create_issue", {}, "mcp__github__create_issue"),
])
def test_activity_wording(tmp_path, tool_name, tool_input, expected):
    feed(tmp_path, tool_event(tool_name, tool_input), now=101.0)

    assert activity_rows(tmp_path) == [("demo", "Working", expected)]


def test_post_tool_use_also_updates_activity(tmp_path):
    feed(tmp_path, tool_event("Read", {"file_path": "/w/spec.md"}), now=101.0)
    feed(tmp_path, payload("11-Stop.json"), now=102.0)
    feed(tmp_path, tool_event("Grep", {}, fixture="05-PostToolUse.json"), now=103.0)

    assert activity_rows(tmp_path) == [("demo", "Working", "searching")]


@pytest.mark.parametrize("kind", [
    "permission_prompt", "agent_needs_input", "elicitation_dialog", "elicitation_url_dialog",
])
def test_notification_waiting_on_user_sets_needs_input(tmp_path, kind):
    feed(tmp_path, payload("02-UserPromptSubmit.json"), now=100.0)
    feed(tmp_path, payload("13-Notification.json", notification_type=kind), now=101.0)

    assert rows(tmp_path) == [("demo", "Needs input")]


@pytest.mark.parametrize("kind", ["idle_prompt", "auth_success", "elicitation_complete"])
def test_other_notifications_leave_status_alone(tmp_path, kind):
    feed(tmp_path, payload("02-UserPromptSubmit.json"), now=100.0)
    feed(tmp_path, payload("13-Notification.json", notification_type=kind), now=101.0)

    assert rows(tmp_path) == [("demo", "Working")]


def test_tool_event_after_needs_input_returns_to_working(tmp_path):
    feed(tmp_path, payload("02-UserPromptSubmit.json"), now=100.0)
    feed(tmp_path, payload("13-Notification.json"), now=101.0)
    feed(tmp_path, tool_event("Bash", {"command": "make test"}, fixture="05-PostToolUse.json"), now=105.0)

    assert activity_rows(tmp_path) == [("demo", "Working", "running tests")]


def test_subagent_events_do_not_change_the_main_agent(tmp_path):
    feed(tmp_path, tool_event("Read", {"file_path": "/w/spec.md"}), now=100.0)
    feed(tmp_path, payload("11-Stop.json"), now=101.0)
    feed(tmp_path, payload("06-PreToolUse.json"), now=102.0)
    feed(tmp_path, payload("13-Notification.json", agent_id="aab5886215cea38d6"), now=103.0)

    assert activity_rows(tmp_path) == [("demo", "Done", "reading spec.md")]


def live_rows(state_dir, alive_pids, now=350.0):  # before a Done Main agent turns Idle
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



SUB = "aab5886215cea38d6"


def tree(state_dir, now=350.0):  # before a Done Main agent turns Idle
    """Each Session as (folder, status, [(description, status, activity) per Subagent])."""
    return [
        (s.folder, s.main.status, [(a.description, a.status, a.activity) for a in s.subagents])
        for s in snapshot(load_all(state_dir), now)
    ]


def test_subagent_start_adds_a_working_subagent_under_its_main_agent(tmp_path):
    feed(tmp_path, payload("02-UserPromptSubmit.json"), now=100.0)
    feed(tmp_path, payload("04-SubagentStart.json"), now=101.0)

    assert tree(tmp_path) == [("demo", "Working", [("", "Working", "")])]


def test_tool_events_from_a_subagent_update_only_that_subagent(tmp_path):
    feed(tmp_path, tool_event("Agent", {"description": "Count files here"}), now=100.0)
    feed(tmp_path, payload("04-SubagentStart.json"), now=101.0)
    feed(tmp_path, tool_event("Bash", {"command": "ls -la"}, agent_id=SUB), now=102.0)

    assert tree(tmp_path) == [("demo", "Working", [("", "Working", "running ls")])]


def test_subagent_stop_sets_the_subagent_done(tmp_path):
    feed(tmp_path, payload("02-UserPromptSubmit.json"), now=100.0)
    feed(tmp_path, payload("04-SubagentStart.json"), now=101.0)
    feed(tmp_path, payload("09-SubagentStop.json"), now=103.0)

    assert tree(tmp_path, now=104.0) == [("demo", "Working", [("", "Done", "")])]


def test_subagent_stop_for_an_unknown_agent_adds_no_row(tmp_path):
    # Claude Code's internal agents fire SubagentStop with no SubagentStart.
    feed(tmp_path, payload("02-UserPromptSubmit.json"), now=100.0)
    feed(tmp_path, payload("09-SubagentStop.json"), now=101.0)

    assert tree(tmp_path, now=102.0) == [("demo", "Working", [])]


def test_subagent_tool_event_before_subagent_start_still_counts(tmp_path):
    feed(tmp_path, payload("02-UserPromptSubmit.json"), now=100.0)
    feed(tmp_path, tool_event("Read", {"file_path": "/w/spec.md"}, agent_id=SUB), now=101.0)
    feed(tmp_path, payload("04-SubagentStart.json"), now=102.0)  # async hook arriving late

    assert tree(tmp_path) == [("demo", "Working", [("", "Working", "reading spec.md")])]


def transcript_with_subagent(tmp_path, meta_text):
    """A Session transcript path whose subagents folder holds SUB's metadata."""
    session_id = payload("04-SubagentStart.json")["session_id"]
    transcript = tmp_path / "projects" / f"{session_id}.jsonl"
    meta = transcript.parent / session_id / "subagents" / f"agent-{SUB}.meta.json"
    meta.parent.mkdir(parents=True)
    if meta_text is not None:
        meta.write_text(meta_text)
    return transcript, meta


def start_subagent(state_dir, transcript):
    feed(state_dir, payload("02-UserPromptSubmit.json", transcript_path=str(transcript)), now=100.0)
    feed(state_dir, payload("04-SubagentStart.json", transcript_path=str(transcript)), now=101.0)


def test_subagent_row_shows_its_description_from_the_transcript(tmp_path):
    transcript, _ = transcript_with_subagent(
        tmp_path, '{"agentType":"Explore","description":"Count files here","toolUseId":"toolu_01"}'
    )
    start_subagent(tmp_path / "state", transcript)

    assert tree(tmp_path / "state") == [("demo", "Working", [("Count files here", "Working", "")])]


@pytest.mark.parametrize("meta_text", [None, "", "not json", "[]", '{"agentType":"Explore"}'])
def test_unreadable_description_leaves_only_the_activity(tmp_path, meta_text):
    transcript, _ = transcript_with_subagent(tmp_path, meta_text)
    start_subagent(tmp_path / "state", transcript)
    feed(tmp_path / "state", tool_event("Grep", {}, agent_id=SUB), now=102.0)

    assert tree(tmp_path / "state") == [("demo", "Working", [("", "Working", "searching")])]


def test_description_written_after_subagent_start_is_picked_up_later(tmp_path):
    transcript, meta = transcript_with_subagent(tmp_path, None)
    start_subagent(tmp_path / "state", transcript)
    meta.write_text('{"description":"Count files here"}')
    feed(tmp_path / "state", tool_event("Grep", {}, agent_id=SUB, transcript_path=str(transcript)), now=102.0)

    assert tree(tmp_path / "state") == [("demo", "Working", [("Count files here", "Working", "searching")])]


def test_finished_subagent_is_dropped_about_5_seconds_after_finishing(tmp_path):
    feed(tmp_path, payload("02-UserPromptSubmit.json"), now=100.0)
    feed(tmp_path, payload("04-SubagentStart.json"), now=101.0)
    feed(tmp_path, payload("09-SubagentStop.json"), now=110.0)

    # Kept as Done meanwhile, so the Row can play its one-off celebration.
    assert tree(tmp_path, now=114.9) == [("demo", "Working", [("", "Done", "")])]
    assert tree(tmp_path, now=115.0) == [("demo", "Working", [])]


def test_several_sessions_each_nest_their_own_subagents_in_start_order(tmp_path):
    def start(session_id, folder, now):
        feed(tmp_path, payload("02-UserPromptSubmit.json", session_id=session_id, cwd=folder), now=now)

    def sub(session_id, agent_id, command, now):
        feed(tmp_path, payload("04-SubagentStart.json", session_id=session_id, agent_id=agent_id), now=now)
        feed(tmp_path, tool_event("Bash", {"command": command}, session_id=session_id, agent_id=agent_id), now=now + 0.5)

    start("b", "/w/second", now=200.0)
    start("a", "/w/first", now=100.0)
    sub("b", "b2", "make", now=260.0)
    sub("a", "a1", "git log", now=150.0)
    sub("b", "b1", "ls", now=250.0)
    sub("a", "a2", "pytest", now=160.0)
    sub("a", "a3", "cat x", now=170.0)
    feed(tmp_path, payload("06-PreToolUse.json", session_id="a", agent_id="a1"), now=300.0)

    assert tree(tmp_path, now=301.0) == [
        ("first", "Working", [
            ("", "Working", "running ls"),
            ("", "Working", "running tests"),
            ("", "Working", "running cat"),
        ]),
        ("second", "Working", [
            ("", "Working", "running ls"),
            ("", "Working", "running make"),
        ]),
    ]


def test_dead_session_takes_its_subagents_with_it(tmp_path):
    feed(tmp_path, payload("02-UserPromptSubmit.json"), now=100.0, pid=9)
    feed(tmp_path, payload("04-SubagentStart.json"), now=101.0, pid=9)

    assert model.load(tmp_path, 102.0, is_alive=lambda pid: False) == []


def test_late_tool_event_does_not_revive_a_finished_subagent(tmp_path):
    feed(tmp_path, payload("02-UserPromptSubmit.json"), now=100.0)
    feed(tmp_path, payload("04-SubagentStart.json"), now=101.0)
    feed(tmp_path, payload("09-SubagentStop.json"), now=103.0)
    feed(tmp_path, payload("08-PostToolUse.json"), now=104.0)  # async hook arriving late

    assert tree(tmp_path, now=104.0) == [("demo", "Working", [("", "Done", "")])]
