"""The KWin rule file merge, where the Pin puts the Tracker, and where the Dock goes."""

from agent_tracker.pin import Screen, dock_geometry, dock_height, dock_screen, place, pinned_rule, write_rule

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
    # Above fullscreen windows too, such as the deck dashboard.
    assert ours["layer"] == "7" and ours["layerrule"] == "2"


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


def test_no_saved_corner_means_top_left():
    assert place(SCREENS, PRIMARY, None, None, SIZE) == (1928, 8)


def test_the_dock_sits_along_the_bottom_of_its_screen_a_margin_inside():
    s = dock_screen(SCREENS, PRIMARY, "eDP-1")
    # A medium 68px Dock, 8px off the bottom, with 12px above for a Card to bounce into.
    assert dock_geometry(s, "medium") == (8, 2192, 1904, 80)
    assert dock_geometry(s, "large") == (8, 2176, 1904, 96)


def test_dock_sizes_grow_from_small_to_large_and_default_to_medium():
    assert dock_height("small") < dock_height("medium") < dock_height("large")
    assert dock_height("huge") == dock_height("medium")


def test_the_dock_never_goes_on_the_primary_screen():
    assert dock_screen(SCREENS, PRIMARY, "DP-5").name != PRIMARY


def test_an_unplugged_dock_screen_falls_back_to_another_that_is_not_primary():
    assert dock_screen(SCREENS, PRIMARY, "HDMI-1").name in ("eDP-1", "DP-6")


def test_with_only_the_primary_screen_there_is_no_dock_screen():
    assert dock_screen([Screen("eDP-1", 0, 0, 1920, 1200)], "eDP-1", "DP-6") is None
