"""UI shell: refreshes the Tracker model about once a second and shows it in QML."""

import os
import sys
import time
from pathlib import Path

from PySide6.QtCore import Property, QObject, QStandardPaths, QTimer, QUrl, Signal, Slot
from PySide6.QtDBus import QDBusConnection, QDBusMessage
from PySide6.QtGui import QGuiApplication, QWindow
from PySide6.QtMultimedia import QSoundEffect
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtQml import QQmlApplicationEngine

from agent_tracker import jump, model, pin, settings, store

REFRESH_MS = 1000
SOUNDS = Path(__file__).parent / "sounds"


class Tracker(QObject):
    rowsChanged = Signal()
    mutedChanged = Signal()

    def __init__(self, state_dir, settings_path):
        super().__init__()
        self._state_dir = state_dir
        self._settings_path = settings_path
        self.settings = settings.load(settings_path)
        self._rows = []
        self._agents = {}  # Row key -> (session_id, agent_id)
        self._places = {}  # Row key -> (pid, zellij session, zellij pane) of its Session, for the jump
        self._alerts_played = {}  # Row key -> the (Status, repeat) last played
        self._sounds = {}
        for status, name in ((model.DONE, "done.wav"), (model.NEEDS_INPUT, "needs_input.wav")):
            self._sounds[status] = QSoundEffect(self, source=QUrl.fromLocalFile(str(SOUNDS / name)), volume=0.6)
        self._timer = QTimer(self, interval=REFRESH_MS, timeout=self.refresh)
        self._timer.start()
        self.refresh()

    def refresh(self):
        sessions = model.load(self._state_dir, time.time(), model.process_alive, self.settings)
        rows = []
        self._agents, self._places = {}, {}
        for s in sessions:
            for agent in (s.main, *s.subagents):
                # Stable per Agent, so QML can update Rows in place and keep animations running.
                key = f"{s.session_id}.{agent.agent_id}"
                self._agents[key] = (s.session_id, agent.agent_id)
                self._places[key] = (s.pid, s.zellij_session, s.zellij_pane)
                rows.append({
                    "key": key,
                    "session": s.session_id,
                    "subagent": agent.agent_id is not None,
                    "label": agent.description if agent.agent_id else s.folder,
                    "activity": agent.activity,
                    "status": agent.status,
                    "accessory": agent.accessory,
                    "alert": agent.alert,
                    "alertRepeat": agent.alert_repeat,
                    "since": model.short_duration(agent.seconds_in_status),
                    "recent": "\n".join(agent.recent),
                })
        self._play_sounds(rows)
        if rows != self._rows:
            self._rows = rows
            self.rowsChanged.emit()

    def _play_sounds(self, rows):
        """One sound per Alert kind on each new repeat. QML bounces the Crab on the same change."""
        played, to_play = {}, set()
        for row in rows:
            if row["alert"] == model.INACTIVE:
                continue
            played[row["key"]] = (row["status"], row["alertRepeat"])
            if row["alert"] == model.DUE and played[row["key"]] != self._alerts_played.get(row["key"]):
                to_play.add(row["status"])
        self._alerts_played = played
        if not self.settings["muted"]:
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
        if key in self._places:
            jump.to_session(*self._places[key])

    def _get_muted(self):
        return self.settings["muted"]

    def _set_muted(self, muted):
        if muted != self.settings["muted"]:
            self.settings["muted"] = muted
            self.save_settings()
            self.mutedChanged.emit()

    def save_settings(self):
        settings.save(self._settings_path, self.settings)

    muted = Property(bool, _get_muted, _set_muted, notify=mutedChanged)


class Pinner(QObject):
    """Keeps the KWin rule in step with the mode, the Pin, the screens and the window size.

    In Window mode it also remembers the window's size and screen.
    """

    changed = Signal()

    def __init__(self, app, tracker, rules_path, reload_kwin):
        super().__init__()
        self._app = app
        self._tracker = tracker  # owns the settings; sharing them keeps either save from dropping the other's keys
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
        # Through a lambda: connected directly, the signal's value would become the timer's interval.
        for signal in (window.widthChanged, window.heightChanged, window.screenChanged):
            signal.connect(lambda *_: self._timer.start())
        self._apply()

    @Property(bool, notify=changed)
    def compact(self):
        return self._tracker.settings["view"] == "compact"

    @Property("QVariantList", notify=changed)
    def screens(self):
        return [{"name": s.name(), "label": f"{s.name()} {s.model()}".strip()} for s in self._app.screens()]

    @Property(str, notify=changed)
    def screen(self):
        """The screen the Tracker is on: the saved one, or the primary screen while that one is unplugged."""
        saved = self._tracker.settings["pin_screen"]
        names = [s.name() for s in self._app.screens()]
        return saved if saved in names else self._app.primaryScreen().name()

    @Property(str, notify=changed)
    def corner(self):
        return self._tracker.settings["pin_corner"]

    @Property(bool, notify=changed)
    def windowMode(self):
        return self._tracker.settings["mode"] == "window"

    @Property(int, notify=changed)
    def windowWidth(self):
        return self._tracker.settings["window_width"]

    @Property(int, notify=changed)
    def windowHeight(self):
        return self._tracker.settings["window_height"]

    @Slot()
    def toggleMode(self):
        self._set_mode("pinned" if self.windowMode else "window")

    def _set_mode(self, mode):
        self._tracker.settings["mode"] = mode
        self._tracker.save_settings()
        self.changed.emit()  # QML resizes the window for the new mode here
        self._apply()

    @Slot()
    def toggleView(self):
        self._tracker.settings["view"] = "full" if self.compact else "compact"
        self._tracker.save_settings()
        self.changed.emit()

    @Slot(str, str)
    def moveTo(self, screen, corner):
        """Choosing a Pin also returns to Pinned mode."""
        self._tracker.settings.update(pin_screen=screen, pin_corner=corner)
        self._set_mode("pinned")

    def _screens_changed(self, *_):
        self.changed.emit()
        self._timer.start()

    def _apply(self):
        if self._window is None:
            return
        screens = [pin.Screen(s.name(), *s.geometry().getRect()) for s in self._app.screens()]
        size = (self._window.width(), self._window.height())
        primary = self._app.primaryScreen().name()
        if self.windowMode:
            if self._window.isVisible():  # before it maps, its screen is not yet the one KWin puts it on
                self._remember_window(size)
            rule = pin.window_rule(screens, primary, self._tracker.settings["window_screen"])
        else:
            saved = self._tracker.settings["pin_screen"]
            rule = pin.pinned_rule(*pin.place(screens, primary, saved, self.corner, size))
        if rule != self._written:
            pin.write_rule(self._rules_path, rule)
            self._reload_kwin()
            self._written = rule

    def _remember_window(self, size):
        remembered = {"window_screen": self._window.screen().name()}
        if self._window.visibility() != QWindow.Visibility.FullScreen:
            remembered.update(window_width=size[0], window_height=size[1])
        if any(self._tracker.settings[k] != v for k, v in remembered.items()):
            self._tracker.settings.update(remembered)
            self._tracker.save_settings()


def reload_kwin():
    message = QDBusMessage.createMethodCall("org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure")
    QDBusConnection.sessionBus().send(message)


def _server_path():
    """The single-instance socket, in the user's private runtime folder rather than shared /tmp."""
    runtime = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.RuntimeLocation)
    return str(Path(runtime) / "agent-tracker.sock")


def _forward_to_running(command):
    """Send command to a Tracker that is already running. Returns False if there is none."""
    socket = QLocalSocket()
    socket.connectToServer(_server_path())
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
    app.setDesktopFileName("agent-tracker")  # Wayland app id; KWin rules match on it
    tracker = Tracker(store.default_dir(), settings.default_path())

    if override := os.environ.get("AGENT_TRACKER_KWINRULESRC"):
        # A rules file KWin doesn't read, for trying the app out; reloading KWin would be pointless.
        rules_path, reload = Path(override), lambda: None
    else:
        config = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericConfigLocation)
        rules_path, reload = Path(config) / "kwinrulesrc", reload_kwin
    pinner = Pinner(app, tracker, rules_path, reload)

    # A second launch with --toggle-view (bound to a global shortcut) reaches us here.
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    QLocalServer.removeServer(_server_path())
    server.listen(_server_path())

    def read_command():
        socket = server.nextPendingConnection()
        socket.waitForReadyRead(500)
        if bytes(socket.readAll()) == b"toggle-view":
            pinner.toggleView()
        socket.deleteLater()

    server.newConnection.connect(read_command)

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
