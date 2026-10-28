from crabwatch import settings


def test_defaults_when_nothing_is_saved(tmp_path):
    assert settings.load(tmp_path / "settings.json") == {
        "idle_delay": 300, "alert_interval": 8, "muted": False,
        "view": "full", "pin_screen": "", "pin_corner": "top-left",
        "mode": "pinned", "dock_screen": "", "dock_size": "medium",
        "media_bar": True, "theme": "dark", "retro_font": "", "retro_font_size": 16,
    }


def test_saved_settings_come_back_on_the_next_launch(tmp_path):
    path = tmp_path / "config" / "settings.json"
    settings.save(path, {**settings.load(path), "muted": True})

    assert settings.load(path)["muted"] is True
    assert settings.load(path)["alert_interval"] == 8


def test_a_broken_settings_file_falls_back_to_defaults(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text("{not json")

    assert settings.load(path) == settings.DEFAULTS


def test_a_saved_window_mode_loads_as_dock_mode(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text('{"mode": "window"}')
    assert settings.load(path)["mode"] == "dock"


def test_a_saved_theme_comes_back(tmp_path):
    path = tmp_path / "settings.json"
    settings.save(path, {**settings.load(path), "theme": "retro-dark"})
    assert settings.load(path)["theme"] == "retro-dark"


def test_an_unknown_theme_loads_as_dark(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text('{"theme": "neon"}')
    assert settings.load(path)["theme"] == "dark"


def test_a_retro_font_of_ones_own_comes_back(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text('{"retro_font": "/fonts/Mine.ttf", "retro_font_size": 12}')
    loaded = settings.load(path)
    assert (loaded["retro_font"], loaded["retro_font_size"]) == ("/fonts/Mine.ttf", 12)
