"""UI shell: refreshes the Tracker model about once a second and shows it in QML."""

import sys
import time
from pathlib import Path

from PySide6.QtCore import Property, QObject, QTimer, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

from agent_tracker import model, store

REFRESH_MS = 1000


class Tracker(QObject):
    rowsChanged = Signal()

    def __init__(self, state_dir):
        super().__init__()
        self._state_dir = state_dir
        self._rows = []
        self._timer = QTimer(self, interval=REFRESH_MS, timeout=self.refresh)
        self._timer.start()
        self.refresh()

    def refresh(self):
        sessions = model.load(self._state_dir, time.time(), model.process_alive)
        rows = []
        for s in sessions:
            for agent in (s.main, *s.subagents):
                rows.append({
                    # Stable per Agent, so QML can update Rows in place and keep animations running.
                    "key": f"{s.session_id}.{agent.agent_id}",
                    "subagent": agent.agent_id is not None,
                    "label": agent.description if agent.agent_id else s.folder,
                    "activity": agent.activity,
                    "status": agent.status,
                    "accessory": agent.accessory,
                })
        if rows != self._rows:
            self._rows = rows
            self.rowsChanged.emit()

    @Property("QVariantList", notify=rowsChanged)
    def rows(self):
        return self._rows


def main():
    app = QGuiApplication(sys.argv)
    app.setApplicationName("Agent Tracker")
    app.setDesktopFileName("agent-tracker")  # Wayland app id; KWin rules match on it
    tracker = Tracker(store.default_dir())
    engine = QQmlApplicationEngine()
    engine.setInitialProperties({"tracker": tracker})
    engine.load(Path(__file__).parent / "qml" / "Main.qml")
    if not engine.rootObjects():
        sys.exit(1)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
