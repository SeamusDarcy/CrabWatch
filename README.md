<p align="center">
  <img src="crabwatch/icon.svg" width="96" alt="Crabwatch icon: a pixel-art crab">
</p>

<h1 align="center">Crabwatch</h1>

<p align="center">
  See every Claude Code agent on your machine at a glance, as a pixel-art crab.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT"></a>
</p>

<p align="center">
  <img src="docs/screenshots/hero.png" alt="Crabwatch in its three themes side by side: Retro, Dark and Retro Dark, each listing several agents with their crabs, activity and status">
</p>

Crabwatch is a small always-on-top window for KDE Plasma on Wayland. Every Claude Code session running on your machine gets a row, and its subagents appear underneath. Each row shows an animated crab, what the agent is doing right now and its status, so you can tell which agents are working, which are waiting on you and which have finished without switching terminals. When an agent needs you, its crab bounces and a short sound plays. Click the row to jump to that session's terminal.

It is written in Python with PySide6 and QML, and gets its data from Claude Code hooks.

Not affiliated with or endorsed by Anthropic.

## Features

- **One row per agent.** Each Claude Code session gets a row labelled with its project folder. Its subagents sit indented underneath, labelled with their task description. Finished subagents fade out after a few seconds.
- **Status at a glance.** Every agent is in one of four statuses, and the crab acts it out:

  | Status | Meaning | Crab |
  |---|---|---|
  | Working | Busy, needs nothing from you | scuttles sideways |
  | Needs input | Waiting on a permission prompt or a question | waves and hops |
  | Done | Finished its turn; your move | stands still, blinks now and then |
  | Idle | Done for 5 minutes with no reply | falls asleep |

- **Current activity.** A few plain words on what the agent is doing, taken from its last tool call: "editing auth.py", "reading model.py", "searching", "running tests", "browsing", "delegating".
- **Accessories.** Each crab wears one of 15 accessories (a hat, glasses, a scarf and so on), picked from its project folder, so the same repo always gets the same crab. Subagents wear something different from their main agent.
- **Alerts.** When an agent enters Needs input, or a main agent finishes, its crab bounces and a short sound plays (a different one for each). The alert repeats every 8 seconds until you click the row, reply in the terminal or the agent goes Idle. A Needs input alert goes quiet after 5 minutes but keeps bouncing. **Mute** in the menu turns the sounds off.
- **Jump to session.** Clicking a row raises the Konsole window running that session and, if the session runs inside zellij, focuses its pane.
- **Two modes.** *Pinned mode* keeps a small window in any corner of any screen, in a Full or Compact view. *Dock mode* turns it into a dock along the bottom of a second screen. See [Modes](#modes).
- **Media bar.** Shows what is playing in any MPRIS player (Spotify first, then any other player that is playing), with play/pause and next buttons. Scroll over it to change the volume.
- **Three themes.** Dark, Retro and Retro Dark, switched from the right-click menu. See [Themes](#themes).

<p align="center">
  <img src="docs/screenshots/needs-input.png" width="480" alt="An agent in Needs input: its crab waves and its status is highlighted">
</p>

## Themes

Pick a theme under **Theme** in the right-click menu. The choice is saved.

- **Dark**: a translucent dark panel with rounded corners, made to sit next to a dark terminal.
- **Retro**: a modern take on Windows 95/98. Platinum surfaces with 3D bevels, a steel blue title bar, each row in its own sunken box, small pixel status icons and every piece of text in the W95FA pixel font. The title bar's `_` button switches to the Compact view and `×` quits; a status bar counts the agents and how many need input. In Dock mode it draws a Windows 98 style Taskbar.
- **Retro Dark**: the same design on CRT-black surfaces with a darker, dusk steel blue.

<table>
  <tr>
    <td align="center"><img src="docs/screenshots/dark-full.png" height="220" alt="The Dark theme in the Full view"><br>Dark</td>
    <td align="center"><img src="docs/screenshots/retro-full.png" height="220" alt="The Retro theme in the Full view, with a steel blue title bar and bevelled rows"><br>Retro</td>
    <td align="center"><img src="docs/screenshots/retro-dark-full.png" height="220" alt="The Retro Dark theme in the Full view, on black surfaces"><br>Retro Dark</td>
  </tr>
</table>

<p align="center">
  <img src="docs/screenshots/theme-menu.png" width="360" alt="The right-click menu with the Theme submenu open, showing Dark, Retro and Retro Dark">
</p>

The crabs keep their own colours in every theme. The Retro themes can use a different font; see [Configuration](#configuration).

## Modes

### Pinned mode

A small window that stays above other windows, fullscreen ones included, and out of the taskbar and Alt+Tab. Choose its screen and corner under **Pin to** in the menu. It has two views:

- **Full view**: every row with its label, activity and status, plus the Media bar along the bottom.
- **Compact view**: only the crabs, in a small pill (a bevelled box in the Retro themes).

Click anywhere outside a row to switch between the two, or bind the view toggle to a global shortcut (see [Usage](#usage)). The window keeps one size in both views, and clicks on its empty part pass through to the window below.

<p align="center">
  <img src="docs/screenshots/compact.png" width="320" alt="The Compact view: a row of crabs without text">
</p>

### Dock mode

A dock nearly as wide as the screen, along the bottom of a screen other than the primary one. Each session gets a card with a large crab and its activity, its subagents get smaller cards to the right, and the Media bar sits at the right end. Cards shrink as more agents start, and the whole card bounces on an alert. Choose the screen under **Dock on screen** and the size (Small, Medium or Large) under **Dock size**. Dock mode needs a second screen; while only the primary screen is connected, Crabwatch shows Pinned mode.

<p align="center">
  <img src="docs/screenshots/dock-dark.png" alt="Dock mode in the Dark theme: cards with crabs along the bottom of a screen, the Media bar at the right">
</p>

In the Retro themes the dock becomes a Windows 98 style **Taskbar**: a Start button labelled Crabwatch that opens the menu, one task button per agent, and the Media bar in a sunken tray on the right. A task button whose agent needs input is drawn pressed in and tinted. In the Small size each button shows only the crab, the label and a status icon.

<p align="center">
  <img src="docs/screenshots/taskbar-retro.png" alt="The Retro Taskbar in Dock mode, with a Start button, task buttons per agent and a media tray">
</p>
<p align="center">
  <img src="docs/screenshots/taskbar-retro-dark.png" alt="The Retro Dark Taskbar in Dock mode">
</p>
<p align="center">
  <img src="docs/screenshots/taskbar-sizes.png" alt="The Retro Taskbar at different Dock sizes, stacked">
</p>

## How it works

<p align="center">
  <img src="docs/screenshots/how-it-works.svg" alt="How it works: Claude Code sessions send hook events to crabwatch.recorder, which writes one JSON file per agent to ~/.cache/crabwatch/. The Crabwatch app reads them once a second, places its window through a KWin rule and controls media players over MPRIS.">
</p>

1. `install.sh` registers an async command hook in `~/.claude/settings.json` for nine Claude Code events: `SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PostToolUse`, `Notification`, `SubagentStart`, `SubagentStop`, `Stop` and `SessionEnd`.
2. On each event the recorder updates a small JSON state file for that agent: its status, activity, project folder, and the process and zellij pane it runs in. Files are written atomically, and the recorder swallows every error so a hook can never break Claude Code.
3. The app reads the state folder once a second, works out each agent's status, accessory and alert, and removes sessions whose `claude` process has exited.
4. On Wayland a window can't place itself, so Crabwatch writes a KWin window rule (position, keep above, skip taskbar and switcher) into `~/.config/kwinrulesrc` and asks KWin to reload it whenever the pin or dock moves. It edits only its own rule group and leaves your other rules untouched.

Jumping to a session runs a short KWin script that raises the Konsole window hosting that session's process, then calls `zellij action focus-pane-id` for its pane.

## Requirements

- Linux with KDE Plasma 6 on Wayland
- Python 3.12 or newer
- `kscreen-doctor`, `qdbus-qt6` and `busctl` on your `PATH` (all ship with a standard Plasma desktop)
- Claude Code

Optional:

- Konsole, for jumping to a session's window
- zellij 0.44.1 or newer, for jumping to a session's pane
- JetBrainsMono Nerd Font, which the Dark theme uses for its text and the Media bar's button icons
- A second screen, for Dock mode

## Install

```sh
git clone https://github.com/SeamusDarcy/CrabWatch.git
cd CrabWatch
./install.sh
```

`install.sh` creates a virtualenv in `venv/`, installs Crabwatch and PySide6 into it, and then:

- adds async hooks to `~/.claude/settings.json` that record each agent's activity (a backup of the original is saved next to it as `settings.json.crabwatch-backup`);
- adds a "Crabwatch" launcher to your app menu.

Start Crabwatch from the app menu. Sessions started before installing aren't tracked until their next event.

## Usage

| Action | Result |
|---|---|
| Right click | Opens the menu |
| Left click on a row or card | Stops its alert and jumps to its session |
| Left click elsewhere in Pinned mode, or anywhere in the Compact view | Switches between the Full and Compact views |
| Start button (Retro Taskbar) | Opens the menu |
| Scroll over the Media bar | Changes the player's volume |

The menu holds: **Mute**, **Media bar** (show or hide), **Theme**, **Dock mode**, **Full view** / **Compact view**, **Pin to** (screen, then corner), **Dock size**, **Dock on screen** and **Quit**.

**Global shortcut.** The launcher has a "Toggle Compact/Full view" action. Bind it to a key in System Settings > Shortcuts. It runs the app with `--toggle-view`, which tells the running instance to switch views.

## Configuration

Settings are saved in `~/.config/crabwatch/settings.json` (under `$XDG_CONFIG_HOME` if set). Most are set from the menu; these are the ones to edit by hand, while Crabwatch is not running:

| Key | Default | Meaning |
|---|---|---|
| `idle_delay` | `300` | Seconds a main agent stays Done before it becomes Idle |
| `alert_interval` | `8` | Seconds between repeats of an alert |
| `retro_font` | `""` | Path to a font file to use instead of W95FA in the Retro themes (`~` is expanded) |
| `retro_font_size` | `16` | Pixel size of the Retro font |

The menu-backed keys are `muted`, `media_bar`, `theme` (`dark`, `retro` or `retro-dark`), `mode` (`pinned` or `dock`), `view` (`full` or `compact`), `pin_screen`, `pin_corner`, `dock_screen` and `dock_size` (`small`, `medium` or `large`).

Agent state written by the hooks lives in `~/.cache/crabwatch/` (under `$XDG_CACHE_HOME` if set). Set `CRABWATCH_STATE_DIR` to use another folder.

## Uninstall

```sh
./uninstall.sh
```

This removes only Crabwatch's hooks from `~/.claude/settings.json`, keeping any changes you made since, and removes the launcher. The KWin window rule stays behind; delete "Crabwatch pin" in System Settings > Window Management > Window Rules. The settings and state folders above, and the cloned repo with its `venv/`, can then be deleted by hand.

## Development

```sh
venv/bin/pip install -e '.[dev]'
venv/bin/python -m pytest
```

Set `CRABWATCH_KWINRULESRC` to a file path to have the app write its window rule there instead of the real `kwinrulesrc`, which is handy for trying changes without touching KWin.

## Known limitations

- **No frosted-glass blur.** The window is translucent but not blurred. Real blur needs the distro's PySide6 build (matching the system Qt), because the pip wheels lack the Qt private symbols KWin's blur needs.
- **Pane jumping needs zellij 0.44.1 or newer.** Older versions reject the focus action, so clicking a row only raises Konsole.
- **Tested on one setup.** It's built and tested on Fedora with Plasma 6, Konsole and zellij across three screens. Dock mode, the Media bar's buttons and volume, and some menu details haven't been checked on other desktops or layouts yet.
- **Subagent descriptions** come from undocumented Claude Code metadata. If a Claude Code update changes it, subagent rows fall back to showing only their activity.

## Credits and license

MIT. See [LICENSE](LICENSE).

The Retro themes use [W95FA](https://fontsarena.com) by Alina Sava (FontsArena.com), under the SIL Open Font License 1.1 (`crabwatch/fonts/OFL.txt`).
