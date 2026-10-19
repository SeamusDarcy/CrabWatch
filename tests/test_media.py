from agent_tracker import media

SPOTIFY = "org.mpris.MediaPlayer2.spotify"
YOUTUBE = "org.mpris.MediaPlayer2.brave.instance1"


def test_spotify_playing_wins_over_another_player_playing():
    assert media.choose({YOUTUBE: "Playing", SPOTIFY: "Playing"}) == SPOTIFY


def test_another_player_playing_wins_over_spotify_paused():
    assert media.choose({YOUTUBE: "Playing", SPOTIFY: "Paused"}) == YOUTUBE


def test_spotify_paused_shows_when_nothing_plays():
    assert media.choose({YOUTUBE: "Paused", SPOTIFY: "Paused"}) == SPOTIFY


def test_no_media_bar_when_only_other_players_are_paused_or_stopped():
    assert media.choose({YOUTUBE: "Paused", SPOTIFY: "Stopped"}) is None
    assert media.choose({}) is None


def test_summary_reads_title_artist_and_volume():
    props = {
        "PlaybackStatus": {"type": "s", "data": "Playing"},
        "CanGoNext": {"type": "b", "data": True},
        "Volume": {"type": "d", "data": 0.25},
        "Metadata": {"type": "a{sv}", "data": {
            "xesam:title": {"type": "s", "data": "Little by Little"},
            "xesam:artist": {"type": "as", "data": ["Lane 8"]},
        }},
    }
    assert media.summary(SPOTIFY, props) == {
        "player": SPOTIFY, "playing": True, "title": "Little by Little", "artist": "Lane 8",
        "canNext": True, "volume": 0.25,
    }


def test_a_player_without_title_or_volume_shows_its_name_and_no_volume():
    shown = media.summary(YOUTUBE, {"PlaybackStatus": {"type": "s", "data": "Paused"}})
    assert shown["title"] == "Brave"
    assert shown["volume"] == -1
