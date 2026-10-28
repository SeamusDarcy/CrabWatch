<img src="crabwatch/icon.svg" width="96" alt="">

# Crabwatch

A small KDE Plasma window that shows every Claude Code agent running on your machine, each as an animated pixel-art crab. You can see at a glance which agents are working, which are waiting on you, and which have finished.

Not affiliated with or endorsed by Anthropic.

## What it does

- **One row per agent.** Every local Claude Code session gets a row, and its subagents appear indented underneath. Each row shows the project folder (or the subagent's description) and a few words of what it's doing, such as "editing auth.py" or "running tests".
- **Status at a glance.** The crab scuttles while the agent is working, waves when it needs input, stands still when it's done, and falls asleep after 5 idle minutes.
- **Alerts.** When an agent needs input or finishes, its crab bounces and a short sound plays, repeating every 8 seconds until you respond.
- **Accessories.** Each crab wears a hat, glasses or similar, picked from its project folder, so the same repo always gets the same crab.
- **Two modes.**
  - *Pinned*: an always-on-top window in a corner of the screen you choose, with a full view (rows) or a compact view (crabs only).
  - *Dock*: a macOS-style dock along the bottom of a non-primary screen, one card per session, in small, medium or large.
- **Jump to session.** Clicking a row raises the Konsole window running that session, and with zellij, focuses its pane.
- **Media bar.** Shows what's playing in any MPRIS player (Spotify first), with play/pause, next and volume on the scroll wheel.

Everything is in the right-click menu: mute, media bar, mode, view, pin corner, dock screen and size, and quit.

## Requirements

- Linux with KDE Plasma 6 on Wayland
- Python 3.12 or newer
- `kscreen-doctor`, `qdbus-qt6` and `busctl` on your `PATH` (all ship with a standard Plasma desktop)
- Claude Code

Optional:

- Konsole, for jumping to a session's window
- zellij 0.44.1 or newer, for jumping to a session's pane

## Install

```sh
git clone https://github.com/SeamusDarcy/crabwatch.git
cd crabwatch
./install.sh
```

`install.sh` creates a virtualenv in `venv/`, installs PySide6 into it, and then:

- adds async hooks to `~/.claude/settings.json` that record each agent's activity (a backup of the original is saved next to it as `settings.json.crabwatch-backup`);
- adds a "Crabwatch" launcher to your app menu.

Start it from the app menu. Sessions started before installing aren't tracked until their next event.

The launcher also has a "Toggle Compact/Full view" action, which you can bind to a global shortcut in System Settings > Shortcuts.

## Uninstall

```sh
./uninstall.sh
```

This removes only Crabwatch's hooks from `~/.claude/settings.json`, keeping any changes you made since, and removes the launcher.

## Where it keeps things

- Settings: `~/.config/crabwatch/settings.json`
- Agent state written by the hooks: `~/.cache/crabwatch/` (override with `CRABWATCH_STATE_DIR`)

## Development

```sh
venv/bin/pip install -e '.[dev]'
venv/bin/python -m pytest
```

## Known limitations

- **No frosted-glass blur.** The window is translucent but not blurred. Real blur needs the distro's PySide6 build (matching the system Qt), because the pip wheels lack the Qt private symbols KWin's blur needs.
- **Pane jumping needs zellij 0.44.1 or newer.** Older versions reject the focus action, so clicking a row only raises Konsole.
- **Tested on one setup.** It's built and tested on Fedora with Plasma 6, Konsole and zellij across three screens. Dock mode, the media bar's buttons and volume, and some menu details haven't been checked on other desktops or layouts yet.
- **Subagent descriptions** come from undocumented Claude Code metadata. If a Claude Code update changes it, subagent rows fall back to showing only their activity.

## License

MIT. See [LICENSE](LICENSE).

The Retro themes use [W95FA](https://www.dafont.com/w95fa.font) by MadeByArne, under the SIL Open Font License 1.1 (`crabwatch/fonts/OFL.txt`). To use another font in the Retro themes, set `"retro_font"` to a font file and `"retro_font_size"` to its pixel size in `~/.config/crabwatch/settings.json`.
