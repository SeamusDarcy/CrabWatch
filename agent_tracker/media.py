"""Media bar: which Player to show, read and controlled over MPRIS through busctl.

PySide6's QtDBus can't decode MPRIS metadata (a{sv}), so busctl's JSON output does the reading.
"""

import json
import subprocess

PREFIX = "org.mpris.MediaPlayer2."
PATH = "/org/mpris/MediaPlayer2"
PLAYER = "org.mpris.MediaPlayer2.Player"
SPOTIFY = PREFIX + "spotify"


def _busctl(*args):
    """busctl's JSON "data", or None when the call fails."""
    try:
        done = subprocess.run(["busctl", "--user", "--json=short", "--timeout=1", *args],
                              capture_output=True, text=True, timeout=2)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if done.returncode != 0:
        return None
    return json.loads(done.stdout)["data"] if done.stdout.strip() else {}


def _is_spotify(name):
    return name == SPOTIFY or name.startswith(SPOTIFY + ".")


def choose(statuses):
    """The Player to show, from service name -> PlaybackStatus, or None.

    Spotify playing, else any other Player playing, else Spotify paused.
    """
    playing = sorted(name for name, status in statuses.items() if status == "Playing")
    spotify = [name for name in sorted(statuses) if _is_spotify(name)]
    for name in spotify:
        if name in playing:
            return name
    if playing:
        return playing[0]
    return next((name for name in spotify if statuses[name] == "Paused"), None)


def summary(name, props):
    """What the Media bar shows for one Player, from its MPRIS properties."""
    value = lambda key, default: props.get(key, {}).get("data", default)
    metadata = value("Metadata", {})
    artists = metadata.get("xesam:artist", {}).get("data", [])
    # A Player that sends no title, such as Spotify during an ad, shows its own name.
    title = metadata.get("xesam:title", {}).get("data", "") or name.removeprefix(PREFIX).split(".")[0].capitalize()
    return {
        "player": name,
        "playing": value("PlaybackStatus", "") == "Playing",
        "title": title,
        "artist": ", ".join(a for a in artists if a),
        "canNext": value("CanGoNext", False),
        "volume": value("Volume", -1.0),  # -1 means the Player has no volume
    }


def now_playing():
    """The Media bar's contents, or {} when no Player qualifies."""
    names = _busctl("call", "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "ListNames")
    props = {}
    for name in (names[0] if names else []):
        if name.startswith(PREFIX):
            found = _busctl("call", name, PATH, "org.freedesktop.DBus.Properties", "GetAll", "s", PLAYER)
            if found:
                props[name] = found[0]
    chosen = choose({name: p.get("PlaybackStatus", {}).get("data", "") for name, p in props.items()})
    return summary(chosen, props[chosen]) if chosen else {}


def play_pause(name):
    _busctl("call", name, PATH, PLAYER, "PlayPause")


def next_track(name):
    _busctl("call", name, PATH, PLAYER, "Next")


def set_volume(name, volume):
    _busctl("set-property", name, PATH, PLAYER, "Volume", "d", str(volume))
