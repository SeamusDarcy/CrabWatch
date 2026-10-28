"""Pinned mode and Dock mode: the KWin window rule that pins the Tracker (ADR-0001)."""

from pathlib import Path
from typing import NamedTuple

from crabwatch import store
from crabwatch.settings import DEFAULTS

GROUP = "crabwatch"
FORCE = "2"
CRITICAL_NOTIFICATION_LAYER = "7"  # KWin's layer above fullscreen windows
CORNERS = ["top-left", "top-right", "bottom-left", "bottom-right"]
DEFAULT_CORNER = DEFAULTS["pin_corner"]
MARGIN = 8
DOCK_HEIGHTS = {"small": 52, "medium": 68, "large": 84}
DOCK_HEADROOM = 12  # clear space above the Dock for a Card to bounce into


class Screen(NamedTuple):
    """A connected screen in KWin's global logical coordinates; name is the connector, e.g. DP-5."""

    name: str
    x: int
    y: int
    width: int
    height: int


def chosen_screen(screens, primary, saved):
    """The saved screen, or the primary one when it is unplugged or none is saved."""
    by_name = {s.name: s for s in screens}
    return by_name.get(saved) or by_name[primary]


def place(screens, primary, pin_screen, corner, size):
    """Top-left (x, y) for a window of size (w, h) at the Pin, on the primary screen if pin_screen is gone."""
    s = chosen_screen(screens, primary, pin_screen)
    vertical, horizontal = (corner if corner in CORNERS else DEFAULT_CORNER).split("-")
    w, h = size
    x = s.x + MARGIN if horizontal == "left" else s.x + s.width - w - MARGIN
    y = s.y + MARGIN if vertical == "top" else s.y + s.height - h - MARGIN
    return x, y


def pinned_rule(x, y):
    """Keys for a rule that holds the Tracker at (x, y), above other windows, out of taskbar and alt-tab.

    "Keep above" alone leaves it under an active fullscreen window, so the rule also raises its layer.
    """
    rule = {
        "Description": "Crabwatch pin",
        "wmclass": GROUP,  # the app's desktopFileName, which is its Wayland app id
        "wmclassmatch": "1",  # exact
        "wmclasscomplete": "false",
        "types": "1",  # normal windows
        "position": f"{x},{y}",
        "positionrule": FORCE,
        "layer": CRITICAL_NOTIFICATION_LAYER,
        "layerrule": FORCE,
    }
    for flag in ("above", "skiptaskbar", "skipswitcher"):
        rule[flag] = "true"
        rule[flag + "rule"] = FORCE
    return rule


def dock_screen(screens, primary, saved):
    """The Dock's screen: the saved one, else another that is not primary, else None."""
    others = [s for s in screens if s.name != primary]
    return next((s for s in others if s.name == saved), others[0] if others else None)


def dock_height(size):
    """The Dock's height for size small, medium or large; medium for anything else."""
    return DOCK_HEIGHTS.get(size, DOCK_HEIGHTS["medium"])


def dock_geometry(screen, size):
    """(x, y, width, height) of the Dock's window: the Dock a margin inside the bottom of screen, plus headroom."""
    height = dock_height(size) + DOCK_HEADROOM
    return screen.x + MARGIN, screen.y + screen.height - height - MARGIN, screen.width - 2 * MARGIN, height


def write_rule(path, rule):
    """Put our rule group into the kwinrulesrc at path, or take it out if rule is None.

    Edits only our group and the Order list, so the user's own rules stay byte for byte.
    """
    path = Path(path)
    sections = _parse(path.read_text() if path.exists() else "")
    if GROUP in sections:
        del sections[GROUP]
        _drop_trailing_blank(sections)
    if "General" not in sections:
        sections = {None: sections.pop(None), "General": ["[General]\n", "\n"], **sections}
    general = sections["General"]
    order = _order(sections)
    if rule is not None:
        order.append(GROUP)
        if not _ends_blank(sections):
            _last(sections).append("\n")
        sections[GROUP] = [f"[{GROUP}]\n"] + [f"{k}={v}\n" for k, v in rule.items()]
    _set_order(general, order)
    path.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(path, "".join(line for lines in sections.values() for line in lines))


def _parse(text):
    """Split INI text into {group name: raw lines}, header line included. Key None holds lines before any group."""
    sections, name = {None: []}, None
    for line in text.splitlines(keepends=True):
        if line.startswith("["):
            name = line.strip()[1:-1]
            sections[name] = []
        sections[name].append(line if line.endswith("\n") else line + "\n")
    return sections


def _order(sections):
    for line in sections["General"]:
        if line.startswith("Order="):
            return [g for g in line.strip()[len("Order="):].split(",") if g and g != GROUP]
    # No Order key: list the groups already in the file, so they stay active.
    return [g for g in sections if g not in (None, "General", GROUP)]


def _set_order(general, order):
    line = f"Order={','.join(order)}\n"
    for i, old in enumerate(general):
        if old.startswith("Order="):
            general[i] = line
            return
    general.insert(1, line)


def _last(sections):
    return list(sections.values())[-1]


def _ends_blank(sections):
    lines = _last(sections)
    return not lines or lines[-1].strip() == ""


def _drop_trailing_blank(sections):
    lines = _last(sections)
    if len(lines) > 1 and lines[-1].strip() == "":
        lines.pop()
