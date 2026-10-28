"""UI shell: refreshes the Tracker model about once a second and shows it in QML."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

from PySide6.QtCore import Property, QObject, QStandardPaths, QTimer, QUrl, Signal, Slot
from PySide6.QtDBus import QDBusConnection, QDBusMessage
from PySide6.QtGui import QFont, QGuiApplication, QRegion
from PySide6.QtMultimedia import QSoundEffect
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from crabwatch import jump, media, model, pin, settings, store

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
                    "recentText": "\n".join(agent.recent),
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


class Media(QObject):
    """The Media bar's Player, checked once a second, and its controls."""

    changed = Signal()

    def __init__(self, settings, save_settings):
        super().__init__()
        self._settings = settings  # shared with the Tracker, like WindowLayout's
        self._save_settings = save_settings
        self._now = {}
        self._timer = QTimer(self, interval=REFRESH_MS, timeout=self.refresh)
        self._timer.start()
        self.refresh()

    def refresh(self):
        now = media.now_playing() if self._settings["media_bar"] else {}
        if now != self._now:
            self._now = now
            self.changed.emit()

    @Property("QVariantMap", notify=changed)
    def now(self):
        return self._now

    def _get_enabled(self):
        return self._settings["media_bar"]

    def _set_enabled(self, enabled):
        if enabled != self._settings["media_bar"]:
            self._settings["media_bar"] = enabled
            self._save_settings()
            self.refresh()
            self.changed.emit()

    enabled = Property(bool, _get_enabled, _set_enabled, notify=changed)

    @Slot()
    def playPause(self):
        if self._now:
            media.play_pause(self._now["player"])
            self.refresh()

    @Slot()
    def next(self):
        if self._now:
            media.next_track(self._now["player"])
            self.refresh()

    @Slot(float)
    def setVolume(self, volume):
        """Shown at once, so quick wheel steps build on each other before the next check."""
        if self._now and self._now["volume"] >= 0:
            volume = min(1.0, max(0.0, volume))
            media.set_volume(self._now["player"], volume)
            self._now = {**self._now, "volume": volume}
            self.changed.emit()


def kde_primary():
    """KDE's primary screen, priority 1 in kscreen; None when kscreen-doctor cannot say."""
    try:
        out = subprocess.run(["kscreen-doctor", "-j"], capture_output=True, text=True, timeout=2).stdout
        return next(o["name"] for o in json.loads(out)["outputs"] if o.get("enabled") and o.get("priority") == 1)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, StopIteration):
        return None


class WindowLayout(QObject):
    """The Tracker window's mode, view, Pin and Dock screen, and the KWin rule that keeps it there."""

    changed = Signal()

    def __init__(self, app, settings, save_settings, rules_path, reload_kwin):
        super().__init__()
        self._app = app
        # Shared with the Tracker, so either save keeps the other's keys.
        self._settings = settings
        self._save_settings = save_settings
        self._rules_path = rules_path
        self._reload_kwin = reload_kwin
        self._window = None
        self._written = None
        # Coalesce the bursts of size and screen signals into one rule write.
        self._timer = QTimer(self, singleShot=True, interval=100, timeout=self._apply)
        self._kde_primary = kde_primary()
        self._pinned_size = (0, 0)
        for signal in (app.screenAdded, app.screenRemoved, app.primaryScreenChanged):
            signal.connect(self._screens_changed)

    def attach(self, window):
        self._window = window
        # Through a lambda: connected directly, the signal's value would become the timer's interval.
        for signal in (window.widthChanged, window.heightChanged):
            signal.connect(lambda *_: self._timer.start())
        self._apply()

    @Property(bool, notify=changed)
    def compact(self):
        return self._settings["view"] == "compact"

    @Property("QVariantList", notify=changed)
    def screens(self):
        return [{"name": s.name(), "label": f"{s.name()} {s.model()}".strip()} for s in self._app.screens()]

    @Property("QVariantList", notify=changed)
    def dockScreens(self):
        """The screens the Dock may use: all but the primary one."""
        primary = self._primary()
        return [s for s in self.screens if s["name"] != primary]

    @Property("QVariantList", constant=True)
    def corners(self):
        return [{"name": c, "label": c.replace("-", " ").capitalize()} for c in pin.CORNERS]

    @Property(str, notify=changed)
    def screen(self):
        """The screen the Tracker is pinned to."""
        return pin.chosen_screen(self._screens(), self._primary(), self._settings["pin_screen"]).name

    def _screens(self):
        return [pin.Screen(s.name(), *s.geometry().getRect()) for s in self._app.screens()]

    def _primary(self):
        # Qt on Wayland takes the first screen KWin announces as primary, often the laptop's, so ask KDE.
        return self._kde_primary or self._app.primaryScreen().name()

    def _dock_screen(self):
        return pin.dock_screen(self._screens(), self._primary(), self._settings["dock_screen"])

    @Property(str, notify=changed)
    def corner(self):
        return self._settings["pin_corner"]

    @Property(bool, notify=changed)
    def dockChosen(self):
        """Dock mode is the chosen mode, even while no screen allows it."""
        return self._settings["mode"] == "dock"

    @Property(bool, notify=changed)
    def dockMode(self):
        """The Dock is showing: Dock mode is chosen and a screen other than the primary one is connected."""
        return self.dockChosen and self._dock_screen() is not None

    @Property(str, notify=changed)
    def dockScreen(self):
        s = self._dock_screen()
        return s.name if s else ""

    @Property(int, notify=changed)
    def dockWidth(self):
        s = self._dock_screen()
        return pin.dock_geometry(s, self.dockSize)[2] if s else 0

    @Property(str, notify=changed)
    def dockSize(self):
        return self._settings["dock_size"]

    @Property(int, notify=changed)
    def dockHeight(self):
        return pin.dock_height(self.dockSize)

    @Property(int, notify=changed)
    def dockWindowHeight(self):
        return self.dockHeight + pin.DOCK_HEADROOM

    @Slot()
    def toggleMode(self):
        self._set_mode("pinned" if self.dockChosen else "dock")

    def _set_mode(self, mode):
        self._settings["mode"] = mode
        self._save_settings()
        self.changed.emit()  # QML resizes the window for the new mode here
        self._apply()

    @Slot()
    def toggleView(self):
        self._settings["view"] = "full" if self.compact else "compact"
        self._save_settings()
        self.changed.emit()

    @Slot(str, str)
    def moveTo(self, screen, corner):
        """Choosing a Pin also returns to Pinned mode."""
        self._settings.update(pin_screen=screen, pin_corner=corner)
        self._set_mode("pinned")

    @Slot(str)
    def setDockSize(self, size):
        self._settings["dock_size"] = size
        self._save_settings()
        self.changed.emit()
        self._apply()

    @Property(str, notify=changed)
    def theme(self):
        return self._settings["theme"]

    @Property(str, notify=changed)
    def retroFont(self):
        """A font file of the user's own for the Retro themes, as a URL; empty for W95FA."""
        font = self._settings["retro_font"]
        return QUrl.fromLocalFile(str(Path(font).expanduser())).toString() if font else ""

    @Property(int, notify=changed)
    def retroFontSize(self):
        return self._settings["retro_font_size"]

    @Slot(str)
    def setTheme(self, name):
        self._settings["theme"] = name
        self._save_settings()
        self.changed.emit()
        self._apply()

    @Slot(int, int)
    def setPinnedSize(self, width, height):
        """The pinned panel's size, inside the larger window; clicks outside it pass through."""
        self._pinned_size = (width, height)
        if self._window is not None and not self.dockMode:
            self._window.setMask(self._pinned_mask())

    def _pinned_mask(self):
        w, h = self._pinned_size
        x = self._window.width() - w if self.corner.endswith("right") else 0
        y = self._window.height() - h if self.corner.startswith("bottom") else 0
        return QRegion(x, y, w, h)

    @Slot(str)
    def dockTo(self, screen):
        """Choosing a Dock screen also switches to Dock mode."""
        self._settings["dock_screen"] = screen
        self._set_mode("dock")

    def _screens_changed(self, *_):
        self._kde_primary = kde_primary()
        self.changed.emit()
        self._timer.start()

    def _apply(self):
        if self._window is None:
            return
        if self.dockMode:
            x, y, w, h = pin.dock_geometry(self._dock_screen(), self.dockSize)
            # Clicks pass through the headroom above the Dock to the window below.
            self._window.setMask(QRegion(0, pin.DOCK_HEADROOM, w, h - pin.DOCK_HEADROOM))
        else:
            self._window.setMask(self._pinned_mask())
            size = (self._window.width(), self._window.height())
            x, y = pin.place(self._screens(), self._primary(), self._settings["pin_screen"], self.corner, size)
        rule = pin.pinned_rule(x, y)
        if rule != self._written:
            pin.write_rule(self._rules_path, rule)
            self._reload_kwin()
            self._written = rule


def reload_kwin():
    message = QDBusMessage.createMethodCall("org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure")
    QDBusConnection.sessionBus().send(message)


def _server_path():
    """The single-instance socket, in the user's private runtime folder rather than shared /tmp."""
    runtime = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.RuntimeLocation)
    return str(Path(runtime) / "crabwatch.sock")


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
    app.setApplicationName("Crabwatch")
    app.setDesktopFileName("crabwatch")  # Wayland app id; KWin rules match on it
    app.setFont(QFont("JetBrainsMono Nerd Font"))  # the terminal's font
    QQuickStyle.setStyle("Basic")  # a style whose menus can be restyled
    tracker = Tracker(store.default_dir(), settings.default_path())

    if override := os.environ.get("CRABWATCH_KWINRULESRC"):
        # A rules file KWin doesn't read, for trying the app out; reloading KWin would be pointless.
        rules_path, reload = Path(override), lambda: None
    else:
        config = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericConfigLocation)
        rules_path, reload = Path(config) / "kwinrulesrc", reload_kwin
    window_layout = WindowLayout(app, tracker.settings, tracker.save_settings, rules_path, reload)

    # A second launch with --toggle-view (bound to a global shortcut) reaches us here.
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    QLocalServer.removeServer(_server_path())
    server.listen(_server_path())

    def read_command():
        socket = server.nextPendingConnection()
        socket.waitForReadyRead(500)
        if bytes(socket.readAll()) == b"toggle-view":
            window_layout.toggleView()
        socket.deleteLater()

    server.newConnection.connect(read_command)

    engine = QQmlApplicationEngine()
    media_bar = Media(tracker.settings, tracker.save_settings)
    engine.setInitialProperties({"tracker": tracker, "windowLayout": window_layout, "media": media_bar})
    engine.load(Path(__file__).parent / "qml" / "Main.qml")
    if not engine.rootObjects():
        sys.exit(1)
    window = engine.rootObjects()[0]
    window_layout.attach(window)  # write the rule before the window maps, so KWin places it at once
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
