"""Pinned mode: the KWin rule file merge and where the Pin puts the Tracker."""

from agent_tracker.pin import Screen, place, pinned_rule, window_rule, write_rule

USER_RULES = """\
[General]
Order=deck-laptop

[deck-laptop]
Description=Deck dashboard fullscreen on laptop screen
fullscreen=true
fullscreenrule=2
position=0,1080
positionrule=2
title=Deck
titlematch=2
wmclass=konsole
wmclasscomplete=false
wmclassmatch=2
"""


def groups(path):
    """Parse an INI file into {group: {key: value}}."""
    result, group = {}, None
    for line in path.read_text().splitlines():
        if line.startswith("["):
            group = result.setdefault(line.strip("[]"), {})
        elif "=" in line:
            key, value = line.split("=", 1)
            group[key] = value
    return result


def test_adding_the_rule_keeps_the_users_rules_and_appends_to_order(tmp_path):
    rc = tmp_path / "kwinrulesrc"
    rc.write_text(USER_RULES)

    write_rule(rc, pinned_rule(1900, 0))

    g = groups(rc)
    assert g["General"]["Order"] == "deck-laptop,agent-tracker"
    assert g["deck-laptop"]["wmclass"] == "konsole"
    assert g["deck-laptop"]["position"] == "0,1080"
    ours = g["agent-tracker"]
    assert ours["wmclass"] == "agent-tracker" and ours["wmclassmatch"] == "1"
    assert ours["position"] == "1900,0" and ours["positionrule"] == "2"
    for flag in ("above", "skiptaskbar", "skipswitcher"):
        assert ours[flag] == "true" and ours[flag + "rule"] == "2"


def test_rewriting_the_rule_moves_the_pin_without_duplicating_it(tmp_path):
    rc = tmp_path / "kwinrulesrc"
    rc.write_text(USER_RULES)

    write_rule(rc, pinned_rule(1900, 0))
    write_rule(rc, pinned_rule(3700, 1000))

    assert rc.read_text().count("[agent-tracker]") == 1
    g = groups(rc)
    assert g["General"]["Order"] == "deck-laptop,agent-tracker"
    assert g["agent-tracker"]["position"] == "3700,1000"


def test_removing_the_rule_restores_the_users_file(tmp_path):
    rc = tmp_path / "kwinrulesrc"
    rc.write_text(USER_RULES)

    write_rule(rc, pinned_rule(1900, 0))
    write_rule(rc, None)

    assert rc.read_text() == USER_RULES


def test_a_missing_file_gets_just_our_rule(tmp_path):
    rc = tmp_path / "config" / "kwinrulesrc"

    write_rule(rc, pinned_rule(10, 20))

    g = groups(rc)
    assert g["General"] == {"Order": "agent-tracker"}
    assert g["agent-tracker"]["position"] == "10,20"


def test_a_file_without_order_keeps_its_groups_active(tmp_path):
    rc = tmp_path / "kwinrulesrc"
    rc.write_text(USER_RULES.replace("Order=deck-laptop\n", ""))

    write_rule(rc, pinned_rule(10, 20))

    assert groups(rc)["General"]["Order"] == "deck-laptop,agent-tracker"


# The user's real layout: two monitors side by side above the laptop screen.
SCREENS = [
    Screen("DP-5", 1920, 0, 1920, 1080),
    Screen("eDP-1", 0, 1080, 1920, 1200),
    Screen("DP-6", 0, 0, 1920, 1080),
]
PRIMARY = "DP-5"
SIZE = (280, 100)


def test_each_corner_sits_a_margin_inside_the_chosen_screen():
    assert place(SCREENS, PRIMARY, "eDP-1", "top-left", SIZE) == (8, 1088)
    assert place(SCREENS, PRIMARY, "eDP-1", "top-right", SIZE) == (1632, 1088)
    assert place(SCREENS, PRIMARY, "eDP-1", "bottom-left", SIZE) == (8, 2172)
    assert place(SCREENS, PRIMARY, "eDP-1", "bottom-right", SIZE) == (1632, 2172)


def test_an_unplugged_screen_falls_back_to_the_primary_screen():
    assert place(SCREENS, PRIMARY, "HDMI-1", "top-right", SIZE) == (3552, 8)


def test_no_saved_pin_means_top_right_of_the_primary_screen():
    assert place(SCREENS, PRIMARY, None, None, SIZE) == (3552, 8)


def test_window_mode_rule_turns_the_pin_off_but_starts_on_the_saved_screen(tmp_path):
    rc = tmp_path / "kwinrulesrc"
    write_rule(rc, pinned_rule(1900, 0))

    write_rule(rc, window_rule(SCREENS, PRIMARY, "eDP-1"))

    ours = groups(rc)["agent-tracker"]
    # Forced off: "don't affect" would leave the pinned window above and out of the taskbar.
    for flag in ("above", "skiptaskbar", "skipswitcher"):
        assert ours[flag] == "false" and ours[flag + "rule"] == "2"
    # Applied only when the window opens, so the user can still move it.
    assert ours["position"] == "40,1120" and ours["positionrule"] == "3"


def test_window_mode_on_an_unplugged_screen_opens_on_the_primary_screen():
    assert window_rule(SCREENS, PRIMARY, "HDMI-1")["position"] == "1960,40"
