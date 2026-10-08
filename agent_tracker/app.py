"""UI shell: refreshes the Tracker model about once a second and shows it in QML."""

import os
import sys
import time
from pathlib import Path

from PySide6.QtCore import Property, QObject, QSettings, QStandardPaths, QTimer, Signal, Slot
from PySide6.QtDBus import QDBusConnection, QDBusMessage
from PySide6.QtGui import QGuiApplication
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtQml import QQmlApplicationEngine

from agent_tracker import model, pin, store

REFRESH_MS = 1000
SERVER = "agent-tracker"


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


class Pinner(QObject):
    """Pinned mode: keeps the KWin rule in step with the Pin, the screens and the window size."""

    changed = Signal()

    def __init__(self, app, settings, rules_path, reload_kwin):
        super().__init__()
        self._app = app
        self._settings = settings
        self._rules_path = rules_path
        self._reload_kwin = reload_kwin
        self._window = None
        self._written = None
        # Coalesce the bursts of size and screen signals into one rule write.
        self._timer = QTimer(self, singleShot=True, interval=100, timeout=self._apply)
        for signal in (app.screenAdded, app.screenRemoved, app.primaryScreenChanged):
            signal.connect(self._screens_changed)

    def attach(self, window):
        self._window = window
        window.widthChanged.connect(self._timer.start)
        window.heightChanged.connect(self._timer.start)
        self._apply()

    @Property(bool, notify=changed)
    def compact(self):
        return self._settings.value("view", "full") == "compact"

    @Property("QVariantList", notify=changed)
    def screens(self):
        return [{"name": s.name(), "label": f"{s.name()} {s.model()}".strip()} for s in self._app.screens()]

    @Property(str, notify=changed)
    def screen(self):
        """The screen the Tracker is on: the saved one, or the primary screen while that one is unplugged."""
        saved = self._settings.value("pinScreen", "")
        names = [s.name() for s in self._app.screens()]
        return saved if saved in names else self._app.primaryScreen().name()

    @Property(str, notify=changed)
    def corner(self):
        return self._settings.value("pinCorner", pin.DEFAULT_CORNER)

    @Slot()
    def toggleView(self):
        self._settings.setValue("view", "full" if self.compact else "compact")
        self.changed.emit()

    @Slot(str, str)
    def moveTo(self, screen, corner):
        self._settings.setValue("pinScreen", screen)
        self._settings.setValue("pinCorner", corner)
        self.changed.emit()
        self._apply()

    def _screens_changed(self, *_):
        self.changed.emit()
        self._timer.start()

    def _apply(self):
        if self._window is None:
            return
        screens = [pin.Screen(s.name(), *s.geometry().getRect()) for s in self._app.screens()]
        size = (self._window.width(), self._window.height())
        primary = self._app.primaryScreen().name()
        saved = self._settings.value("pinScreen", "")
        rule = pin.pinned_rule(*pin.place(screens, primary, saved, self.corner, size))
        if rule != self._written:
            pin.write_rule(self._rules_path, rule)
            self._reload_kwin()
            self._written = rule


def reload_kwin():
    message = QDBusMessage.createMethodCall("org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure")
    QDBusConnection.sessionBus().send(message)


def _forward_to_running(command):
    """Send command to a Tracker that is already running. Returns False if there is none."""
    socket = QLocalSocket()
    socket.connectToServer(SERVER)
    if not socket.waitForConnected(500):
        return False
    socket.write(command.encode())
    socket.waitForBytesWritten(500)
    return True


def main():
    command = "toggle-view" if "--toggle-view" in sys.argv else "show"
    if _forward_to_running(command):
        return
    app = QGuiApplication(sys.argv)
    app.setApplicationName("Agent Tracker")
    app.setOrganizationName("agent-tracker")
    app.setDesktopFileName("agent-tracker")  # Wayland app id; KWin rules match on it

    if override := os.environ.get("AGENT_TRACKER_KWINRULESRC"):
        # A rules file KWin doesn't read, for trying the app out; reloading KWin would be pointless.
        rules_path, reload = Path(override), lambda: None
    else:
        config = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericConfigLocation)
        rules_path, reload = Path(config) / "kwinrulesrc", reload_kwin
    pinner = Pinner(app, QSettings(), rules_path, reload)

    # A second launch with --toggle-view (bound to a global shortcut) reaches us here.
    server = QLocalServer()
    QLocalServer.removeServer(SERVER)
    server.listen(SERVER)

    def read_command():
        socket = server.nextPendingConnection()
        socket.waitForReadyRead(500)
        if bytes(socket.readAll()) == b"toggle-view":
            pinner.toggleView()
        socket.deleteLater()

    server.newConnection.connect(read_command)

    tracker = Tracker(store.default_dir())
    engine = QQmlApplicationEngine()
    engine.setInitialProperties({"tracker": tracker, "pinner": pinner})
    engine.load(Path(__file__).parent / "qml" / "Main.qml")
    if not engine.rootObjects():
        sys.exit(1)
    window = engine.rootObjects()[0]
    pinner.attach(window)  # write the rule before the window maps, so KWin places it at once
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
