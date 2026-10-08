"""Seam 1 for Accessories: hook payloads -> recorder -> snapshot, with a controlled clock."""

from datetime import datetime

from agent_tracker import recorder
from agent_tracker.model import snapshot
from agent_tracker.store import load_all
from test_tracking import payload

JUNE = datetime(2026, 6, 15, 12).timestamp()


def start(state_dir, session_id, cwd, now=100.0):
    data = payload("01-SessionStart.json", session_id=session_id, cwd=cwd)
    recorder.record(data, state_dir, now=now, pid=4242, env={})


def accessories(state_dir, now=JUNE):
    return [s.main.accessory for s in snapshot(load_all(state_dir), now)]


def test_same_folder_gets_the_same_accessory_every_time(tmp_path):
    start(tmp_path / "a", "s1", "/w/demo")
    start(tmp_path / "b", "s2", "/w/demo", now=500.0)

    assert accessories(tmp_path / "a") == accessories(tmp_path / "b")
    assert accessories(tmp_path / "a", now=JUNE + 3600) == accessories(tmp_path / "a")


def test_two_open_sessions_in_one_folder_get_different_accessories(tmp_path):
    start(tmp_path, "s1", "/w/demo", now=100.0)
    first = accessories(tmp_path)
    start(tmp_path, "s2", "/w/demo", now=200.0)

    both = accessories(tmp_path)
    assert both[0] == first[0]
    assert both[1] != both[0]


def test_many_open_sessions_never_share_an_accessory(tmp_path):
    for i in range(15):
        start(tmp_path, f"s{i}", f"/w/repo{i % 3}", now=100.0 + i)

    assert len(set(accessories(tmp_path))) == 15


DECEMBER = datetime(2026, 12, 15, 12).timestamp()
NEW_YEAR = datetime(2027, 1, 1, 12).timestamp()


def test_santa_hat_overrides_in_december(tmp_path):
    start(tmp_path, "s1", "/w/demo")

    assert accessories(tmp_path, now=DECEMBER) == ["santa_hat"]
    assert accessories(tmp_path, now=NEW_YEAR) == accessories(tmp_path, now=JUNE)
    assert "santa_hat" not in accessories(tmp_path, now=JUNE)


def test_only_one_open_session_wears_the_seasonal_accessory(tmp_path):
    start(tmp_path, "s1", "/w/demo", now=100.0)
    start(tmp_path, "s2", "/w/other", now=200.0)

    december = accessories(tmp_path, now=DECEMBER)
    assert december[0] == "santa_hat"
    assert december[1] == accessories(tmp_path, now=JUNE)[1]


def test_subagent_accessory_differs_from_its_main_agent_and_is_stable(tmp_path):
    start(tmp_path, "s1", "/w/demo")
    for i in range(20):
        data = payload("04-SubagentStart.json", session_id="s1", agent_id=f"agent{i}")
        recorder.record(data, tmp_path, now=101.0 + i, pid=4242, env={})

    def picks(now):
        [session] = snapshot(load_all(tmp_path), now)
        return session.main.accessory, [a.accessory for a in session.subagents]

    for now in (JUNE, DECEMBER):
        main, subagents = picks(now)
        assert main not in subagents
        assert len(set(subagents)) > 1
    assert picks(JUNE + 60) == picks(JUNE)
