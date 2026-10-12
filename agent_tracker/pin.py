"""Pinned mode: the KWin window rule that pins the Tracker (ADR-0001)."""

from pathlib import Path
from typing import NamedTuple

from agent_tracker.settings import DEFAULTS

GROUP = "agent-tracker"
FORCE = "2"
APPLY_INITIALLY = "3"
CORNERS = ["top-left", "top-right", "bottom-left", "bottom-right"]
DEFAULT_CORNER = DEFAULTS["pin_corner"]
MARGIN = 8
WINDOW_OFFSET = 40  # where Window mode opens, from the top-left of its screen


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
    """Keys for a rule that holds the Tracker at (x, y), above other windows, out of taskbar and alt-tab."""
    return _rule("Agent Tracker pin", f"{x},{y}", FORCE, pinned=True)


def window_rule(screens, primary, window_screen):
    """Window mode: an ordinary window, opened on window_screen (or the primary one) and free to move.

    The flags are forced off because "don't affect" would leave the window as the pin rule left it.
    """
    s = chosen_screen(screens, primary, window_screen)
    position = f"{s.x + WINDOW_OFFSET},{s.y + WINDOW_OFFSET}"
    return _rule("Agent Tracker window", position, APPLY_INITIALLY, pinned=False)


def _rule(description, position, position_rule, pinned):
    rule = {
        "Description": description,
        "wmclass": GROUP,  # the app's desktopFileName, which is its Wayland app id
        "wmclassmatch": "1",  # exact
        "wmclasscomplete": "false",
        "types": "1",  # normal windows
        "position": position,
        "positionrule": position_rule,
    }
    for flag in ("above", "skiptaskbar", "skipswitcher"):
        rule[flag] = "true" if pinned else "false"
        rule[flag + "rule"] = FORCE
    return rule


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
    path.write_text("".join(line for lines in sections.values() for line in lines))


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
