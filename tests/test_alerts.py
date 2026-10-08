"""Seam 1 for Alerts: hook payloads in, the snapshot's Alert out, with a controlled clock."""

import json
from pathlib import Path

from agent_tracker import model, recorder

FIXTURES = Path(__file__).parent / "fixtures" / "hooks"


def payload(name, **changes):
    return {**json.loads((FIXTURES / name).read_text()), **changes}


def feed(state_dir, name, now, **changes):
    recorder.record(payload(name, **changes), state_dir, now=now, pid=None, env={})


def main_alert(state_dir, now, **settings):
    """(Status, Alert) of the only Main agent."""
    [session] = model.load(state_dir, now, is_alive=lambda pid: True, settings=settings)
    return session.main.status, session.main.alert


def test_main_agent_entering_done_raises_a_due_alert(tmp_path):
    feed(tmp_path, "02-UserPromptSubmit.json", now=100.0)
    assert main_alert(tmp_path, now=101.0) == ("Working", "inactive")

    feed(tmp_path, "11-Stop.json", now=110.0)
    assert main_alert(tmp_path, now=111.0) == ("Done", "due")


def test_a_new_session_does_not_alert(tmp_path):
    feed(tmp_path, "01-SessionStart.json", now=100.0)

    assert main_alert(tmp_path, now=101.0) == ("Done", "inactive")


def test_needs_input_raises_a_due_alert(tmp_path):
    feed(tmp_path, "02-UserPromptSubmit.json", now=100.0)
    feed(tmp_path, "13-Notification.json", now=101.0)

    assert main_alert(tmp_path, now=102.0) == ("Needs input", "due")


SUB = "aab5886215cea38d6"


def subagent_alert(state_dir, now):
    [session] = model.load(state_dir, now, is_alive=lambda pid: True)
    return [(a.status, a.alert) for a in session.subagents]


def test_subagent_needing_input_alerts_but_finishing_does_not(tmp_path):
    feed(tmp_path, "02-UserPromptSubmit.json", now=100.0)
    feed(tmp_path, "04-SubagentStart.json", now=101.0, agent_id=SUB)
    feed(tmp_path, "13-Notification.json", now=102.0, agent_id=SUB)
    assert subagent_alert(tmp_path, now=103.0) == [("Needs input", "due")]

    feed(tmp_path, "09-SubagentStop.json", now=104.0, agent_id=SUB)
    assert subagent_alert(tmp_path, now=105.0) == [("Done", "inactive")]


def test_done_becomes_idle_and_silent_after_5_minutes(tmp_path):
    feed(tmp_path, "02-UserPromptSubmit.json", now=100.0)
    feed(tmp_path, "11-Stop.json", now=110.0)

    assert main_alert(tmp_path, now=409.9) == ("Done", "due")
    assert main_alert(tmp_path, now=410.0) == ("Idle", "inactive")


def test_idle_delay_is_a_setting(tmp_path):
    feed(tmp_path, "02-UserPromptSubmit.json", now=100.0)
    feed(tmp_path, "11-Stop.json", now=110.0)

    assert main_alert(tmp_path, now=169.9, idle_delay=60) == ("Done", "due")
    assert main_alert(tmp_path, now=170.0, idle_delay=60) == ("Idle", "inactive")


def test_a_subagent_never_becomes_idle(tmp_path):
    feed(tmp_path, "02-UserPromptSubmit.json", now=100.0)
    feed(tmp_path, "04-SubagentStart.json", now=101.0)
    feed(tmp_path, "13-Notification.json", now=102.0, agent_id=SUB)

    assert subagent_alert(tmp_path, now=1000.0) == [("Needs input", "silenced")]


def repeat(state_dir, now, **settings):
    """Which repeat of the Main agent's Alert is playing: 0 on entering the Status."""
    [session] = model.load(state_dir, now, is_alive=lambda pid: True, settings=settings)
    return session.main.alert_repeat


def test_alert_repeats_every_8_seconds(tmp_path):
    feed(tmp_path, "02-UserPromptSubmit.json", now=100.0)
    feed(tmp_path, "11-Stop.json", now=110.0)

    assert [repeat(tmp_path, now) for now in (110.0, 117.9, 118.0, 126.0, 133.0)] == [0, 0, 1, 2, 2]


def test_repeat_interval_is_a_setting(tmp_path):
    feed(tmp_path, "02-UserPromptSubmit.json", now=100.0)
    feed(tmp_path, "13-Notification.json", now=110.0)

    assert [repeat(tmp_path, now, alert_interval=3) for now in (112.9, 113.0, 116.0)] == [0, 1, 2]


def test_needs_input_goes_quiet_after_5_minutes_but_keeps_repeating(tmp_path):
    feed(tmp_path, "02-UserPromptSubmit.json", now=100.0)
    feed(tmp_path, "13-Notification.json", now=110.0)

    assert main_alert(tmp_path, now=409.9) == ("Needs input", "due")
    assert main_alert(tmp_path, now=410.0) == ("Needs input", "silenced")
    assert repeat(tmp_path, now=414.0) == 38


def test_clicking_the_row_acknowledges_the_alert(tmp_path):
    feed(tmp_path, "02-UserPromptSubmit.json", now=100.0)
    feed(tmp_path, "11-Stop.json", now=110.0)
    [session] = model.load(tmp_path, 115.0, is_alive=lambda pid: True)

    model.acknowledge(tmp_path, session.session_id, None, now=115.0)

    assert main_alert(tmp_path, now=116.0) == ("Done", "inactive")


def test_clicking_a_subagent_row_acknowledges_only_that_subagent(tmp_path):
    feed(tmp_path, "02-UserPromptSubmit.json", now=100.0)
    feed(tmp_path, "04-SubagentStart.json", now=101.0)
    feed(tmp_path, "13-Notification.json", now=102.0, agent_id=SUB)
    feed(tmp_path, "13-Notification.json", now=103.0)
    [session] = model.load(tmp_path, 104.0, is_alive=lambda pid: True)

    model.acknowledge(tmp_path, session.session_id, SUB, now=104.0)

    assert subagent_alert(tmp_path, now=105.0) == [("Needs input", "inactive")]
    assert main_alert(tmp_path, now=105.0) == ("Needs input", "due")


def test_a_new_status_after_acknowledging_alerts_again(tmp_path):
    feed(tmp_path, "02-UserPromptSubmit.json", now=100.0)
    feed(tmp_path, "13-Notification.json", now=101.0)
    [session] = model.load(tmp_path, 102.0, is_alive=lambda pid: True)
    model.acknowledge(tmp_path, session.session_id, None, now=102.0)

    feed(tmp_path, "11-Stop.json", now=110.0)

    assert main_alert(tmp_path, now=111.0) == ("Done", "due")


def test_acknowledging_a_session_that_ended_does_nothing(tmp_path):
    model.acknowledge(tmp_path, "gone", None, now=100.0)

    assert model.load(tmp_path, 101.0, is_alive=lambda pid: True) == []


def test_background_subagent_finishing_does_not_acknowledge(tmp_path):
    feed(tmp_path, "02-UserPromptSubmit.json", now=100.0)
    feed(tmp_path, "11-Stop.json", now=110.0)
    feed(tmp_path, "02-UserPromptSubmit.json", now=115.0, prompt="<task-notification>done</task-notification>")
    feed(tmp_path, "11-Stop.json", now=120.0)

    assert main_alert(tmp_path, now=121.0) == ("Done", "due")

