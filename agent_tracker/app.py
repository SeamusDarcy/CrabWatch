"""UI shell: refreshes the Tracker model about once a second and shows it in QML."""

import sys
import time
from pathlib import Path

from PySide6.QtCore import Property, QObject, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QGuiApplication
from PySide6.QtMultimedia import QSoundEffect
from PySide6.QtQml import QQmlApplicationEngine

from agent_tracker import jump, model, settings, store

REFRESH_MS = 1000
SOUNDS = Path(__file__).parent / "sounds"


class Tracker(QObject):
    rowsChanged = Signal()
    mutedChanged = Signal()

    def __init__(self, state_dir, settings_path):
        super().__init__()
        self._state_dir = state_dir
        self._settings_path = settings_path
        self._settings = settings.load(settings_path)
        self._rows = []
        self._agents = {}  # Row key -> (session_id, agent_id)
        self._zellij = {}  # Row key -> (zellij session, zellij pane) of its Session
        self._alerts_played = {}  # Row key -> the (Status, repeat) last played
        self._sounds = {}
        for status, name in (("Done", "done.wav"), ("Needs input", "needs_input.wav")):
            self._sounds[status] = QSoundEffect(self, source=QUrl.fromLocalFile(str(SOUNDS / name)), volume=0.6)
        self._timer = QTimer(self, interval=REFRESH_MS, timeout=self.refresh)
        self._timer.start()
        self.refresh()

    def refresh(self):
        sessions = model.load(self._state_dir, time.time(), model.process_alive, self._settings)
        rows = []
        self._agents, self._zellij = {}, {}
        for s in sessions:
            for agent in (s.main, *s.subagents):
                # Stable per Agent, so QML can update Rows in place and keep animations running.
                key = f"{s.session_id}.{agent.agent_id}"
                self._agents[key] = (s.session_id, agent.agent_id)
                self._zellij[key] = (s.zellij_session, s.zellij_pane)
                rows.append({
                    "key": key,
                    "subagent": agent.agent_id is not None,
                    "label": agent.description if agent.agent_id else s.folder,
                    "activity": agent.activity,
                    "status": agent.status,
                    "accessory": agent.accessory,
                    "alert": agent.alert,
                    "alertRepeat": agent.alert_repeat,
                })
        self._play_sounds(rows)
        if rows != self._rows:
            self._rows = rows
            self.rowsChanged.emit()

    def _play_sounds(self, rows):
        """One sound per Alert kind on each new repeat. QML bounces the Crab on the same change."""
        played, to_play = {}, set()
        for row in rows:
            if row["alert"] == "inactive":
                continue
            played[row["key"]] = (row["status"], row["alertRepeat"])
            if row["alert"] == "due" and played[row["key"]] != self._alerts_played.get(row["key"]):
                to_play.add(row["status"])
        self._alerts_played = played
        if not self._settings["muted"]:
            for status in to_play:
                self._sounds[status].play()

    @Property("QVariantList", notify=rowsChanged)
    def rows(self):
        return self._rows

    @Slot(str)
    def acknowledge(self, key):
        if key in self._agents:
            model.acknowledge(self._state_dir, *self._agents[key], now=time.time())
            self.refresh()

    @Slot(str)
    def jumpTo(self, key):
        """Acknowledge first, so the click stops the Alert even when the jump fails."""
        self.acknowledge(key)
        if key in self._zellij:
            jump.jump(*self._zellij[key])

    def _get_muted(self):
        return self._settings["muted"]

    def _set_muted(self, muted):
        if muted != self._settings["muted"]:
            self._settings["muted"] = muted
            settings.save(self._settings_path, self._settings)
            self.mutedChanged.emit()

    muted = Property(bool, _get_muted, _set_muted, notify=mutedChanged)


def main():
    app = QGuiApplication(sys.argv)
    app.setApplicationName("Agent Tracker")
    app.setDesktopFileName("agent-tracker")  # Wayland app id; KWin rules match on it
    tracker = Tracker(store.default_dir(), settings.default_path())
    engine = QQmlApplicationEngine()
    engine.setInitialProperties({"tracker": tracker})
    engine.load(Path(__file__).parent / "qml" / "Main.qml")
    if not engine.rootObjects():
        sys.exit(1)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
