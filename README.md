<div align="center">

<img src="/assets/cover-photo.jpg" alt="AI-generated photo of a bot fishing" width="360" />
<h1>AutoCastAndReel 1.0</h1>

<p><strong>AutoCastAndReel: A fishing app for WoW</strong></p>


<p>
  <a href="https://github.com/cfranz73/AutoCastAndReel/actions/workflows/ci.yml"><img src="https://github.com/cfranz73/AutoCastAndReel/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://github.com/cfranz73/AutoCastAndReel/blob/main/LICENSE"><img src="https://img.shields.io/github/license/cfranz73/AutoCastAndReel.svg" alt="License: MIT" /></a>
</p>

<p>
  <a href="#install"><b>Install</b></a>
  &nbsp;·&nbsp;
  <a href="#go-fish"><b>Go Fish</b></a>
  &nbsp;·&nbsp;
  <a href="#commands"><b>Commands</b></a>
  &nbsp;·&nbsp;
  <a href="#how-it-works"><b>How It Works</b></a>
  &nbsp;·&nbsp;
  <a href="#license"><b>License</b></a>
</p>
</div>

AutoCastAndReel is a fishing bot for **World of Warcraft: Forever**. It is a fork of
[wow-fishing-forever](https://github.com/rsamf/wow-fishing-forever), itself the successor to the 2019
[wow-fishing-bot](https://github.com/rsamf/wow-fishing-forever/tree/60d0710). It watches the
game window for the built-in interact icon over your bobber, listens to the game's own splash
sound for the bite, and presses your Interact key.

> [!NOTE]
> 🎉 **Announcement** Designed to be accessible to anyone by releasing GUI executables. Enjoy but 
> understand the risks of using such an app!


## Install

### Download an executable (easy, but not recommended)

> [!CAUTION]
> Blizzard uses Warden, an anti-cheat program running alonside World of Warcraft. Warden is known
> to scan for open window titles or process names. They can discover this project and ban "AutoCastAndReel*".
> Thus, it is recommended that you clone, rename the window title and process, and run the python, itself.

Download the programs from the [Releases](https://github.com/cfranz73/AutoCastAndReel/releases)
page. Each release has builds for Windows 10/11 (x86_64), macOS (Apple silicon) and Linux (x86_64):

| file | what it is |
|---|---|
| `AutoCastAndReel-gui-<version>-<platform>` | the window app (run this one) |
| `AutoCastAndReel-<version>-<platform>` | the command-line version |

The executables are not code-signed, so the first launch needs one extra step:

- **Windows:** SmartScreen shows "Windows protected your PC". Click *More info*, then
  *Run anyway*.
- **macOS:** Gatekeeper blocks it. Run `xattr -d com.apple.quarantine AutoCastAndReel-*` in Terminal
  once, and `chmod +x AutoCastAndReel-*` if needed. Intel Macs: use the developer install below.
- **Linux:** `chmod +x AutoCastAndReel-*`.

Verify downloads against `SHA256SUMS.txt` from the same release.

### Run from source

Clone and run in place:

    git clone https://github.com/cfranz73/AutoCastAndReel
    cd AutoCastAndReel
    uv sync --group dev
    uv run AutoCastAndReel doctor

### Additional steps for Mac users

macOS cannot record one app's sound, and it keeps the screen and the keyboard behind privacy
permissions, so a Mac needs a few one-time steps:

1. **Audio.** Install [BlackHole 2ch](https://existential.audio/blackhole/). In *Audio MIDI
   Setup*, click **+** > *Create Multi-Output Device*, tick your speakers (or headphones) and
   BlackHole 2ch, and choose that device in *System Settings > Sound > Output*, so you still
   hear the game. AutoCastAndReel listens to BlackHole by itself; to use another device, pick it on the
   Setup tab and click *Use this device* (this sets `audio.device`). Without BlackHole or
   another virtual device the bot does not start: it never falls back to the microphone.
2. **Permissions.** macOS grants them to the app AutoCastAndReel runs in: Terminal (double-clicking
   `AutoCastAndReel-gui` opens it in Terminal too), or iTerm and the like. In *System Settings > Privacy
   & Security*, switch that app on under:
   - *Screen & System Audio Recording*, to see the game window. Quit and reopen the app after.
   - *Accessibility*, to press keys in the game.
   - *Microphone*, to listen to BlackHole. macOS asks the first time the bot listens.

   Start shows macOS's prompts for the first two, and `AutoCastAndReel doctor` says which are missing.
   macOS 15 also asks whether Terminal may "bypass the system private window picker" when the
   bot first looks at the game, and again about once a month; click *Allow*.

macOS support is new: it has been tested on macOS 15 in a virtual machine with a stand-in game
window, not yet in WoW on a real Mac. Please open an issue if it misbehaves.

## Go Fish

> [!CAUTION]
> **Use at your own risk.** Automating gameplay violates Blizzard's terms of service and can
> get your account banned. This project exists for educational purposes only.

In the game:

1. *Options > Gameplay > Controls*: enable **Auto Loot**.
2. *Options*: turn on **Enable Interact Key**. Then in *Options > Keybindings > Targeting*, bind
   **Interact With Target**. AutoCastAndReel assumes `f`. In WoW: Forever the gold gear only
   shows over the bobber without the mouse when the Interact Key is on, and the bot cannot work
   without the gear.
3. Put **Fishing** on an action bar key. AutoCastAndReel assumes `1`.
4. Type `/console SoftTargetIconGameObject 1` once. This shows the gold gear icon over your
   bobber whenever it is close enough to interact with.
5. *Options > Sound*: set **Ambience** and **Music** to 0 and keep **Sound Effects** up.
6. Optional, a lure: make a macro and put it on an action bar key, then set that key as the
   **Lure key** on the Setup tab (or `lure_key` in the config):

       /use Shiny Bauble
       /use 16

   `/use 16` puts the lure on the fishing pole in your main hand. The bot presses the key before
   its first cast and again every `lure_minutes` (default 10), when the buff runs out. If the lure
   is not in your bags, the macro does nothing and fishing carries on. If a lure is already on
   the pole, Start asks how many minutes it has left (see the pole's tooltip) and puts no lure on
   until it runs out; `AutoCastAndReel run --lure-left N` does the same from the terminal.


**Note to Linux users**: On GNOME, the first synthetic key press opens a "Remote Desktop" dialog. Switch on *Allow Remote Interaction* and click *Share*. Until you do, key presses are silently dropped.

**Note to Wayland users**: A game running as a native Wayland client (e.g. Proton with `PROTON_ENABLE_WAYLAND=1`) is supported on Hyprland: install [`grim`](https://gitlab.freedesktop.org/emersion/grim) for screen capture; keys go through the compositor's virtual keyboard. The game must be on screen while fishing. On other compositors (GNOME, KDE), run the game under Xwayland (`PROTON_ENABLE_WAYLAND=0`): native Wayland windows are hidden from other programs there, so only Xwayland windows show up in the window list.

**Note to Windows users**: You may need to run the program in admin mode.

Stand at the water and run the GUI:

    AutoCastAndReel gui          # or double-click AutoCastAndReel-gui

Or run it from terminal:

    AutoCastAndReel doctor                      # checks the compatibility with this machine
    AutoCastAndReel config                      # creates the config file; edit cast_key / interact_key
    AutoCastAndReel run                         # measures the icon on its first cast; Ctrl-C stops

Every time you press **Start**, AutoCastAndReel shows the windows that are open, each with its icon, title and a snapshot, and asks which one is the game. The one titled "World of Warcraft" comes first, but any window works, so a client in another language or with another title is fine. The bot watches that window, presses keys only while it is focused, and (on Linux and Windows) hears only the app that owns it. Nothing about the choice is saved.

In the terminal, `AutoCastAndReel run` prints the same list with numbers: press Enter for the first window or type a number. A script can answer for you: `echo 1 | AutoCastAndReel run`.

While the bot is running, keep the water in view and the game client in focus, or turn on background fishing:

### Fishing in the background

Tick **Fish while I use another window** on the Setup tab (`background = true` under `[run]` in the config file) and you can work in other windows while the bot fishes. When it hears the splash it brings the game to the front, presses Interact, waits for the loot, casts again, and gives focus back to the window you were in. That takes a few seconds per fish, and anything you type in that time goes to the game. With the option off, the bot pauses whenever the game is not the focused window.

- In the game, turn on **Sound in Background** (*Options > Audio*), or the bot cannot hear the splash.
- Keep the game window open. It can be covered by other windows, but not minimized.
- If the system refuses to hand the game the focus, the bot presses nothing and waits for you to click into the game.
- **GNOME:** allow the "Remote Desktop" prompt. The bot gets back to a native Wayland app (most browsers and editors) by pressing Alt+Tab, so leave Alt+Tab on its default "switch windows".
- **Hyprland:** a game running as a native Wayland window must also stay uncovered on a visible workspace, because the bot can only read the screen there. A game under Xwayland can be covered.
- **macOS:** the bot brings the game's whole app forward, not one window of it.

To vary the bot's rhythm, fill in the `[behavior]` section of the config file (`AutoCastAndReel config --path`): breaks after a stretch of fishing, a reaction delay before Interact, the odd bite let go on purpose, uneven key holds, and a jump before the occasional cast. It is all off by default.

To close the game when the time limit runs out, make a macro with `/quit`, put it on an action bar key, and enter that key as the Quit key on the Setup tab (`quit_key` in the config file). Once the session is over, the bot lets the cast in hand finish, presses the key, and waits up to 30 s for the game window to close (away from an inn, logging out takes 20 s). If the window stays, it presses again, three times at most.

## Commands

| command | what it does |
|---|---|
| `AutoCastAndReel gui` | The setup and fishing window |
| `AutoCastAndReel run [--minutes N]` | Ask which window is the game, then fish from the terminal until Ctrl-C or the session limit |
| `AutoCastAndReel doctor` | Check OS, display, OpenCV, game audio capture, input, config |
| `AutoCastAndReel config` | Create the config file if needed and print the resolved settings |
| `AutoCastAndReel config --path` | Print only the config file location |
| `AutoCastAndReel --version` | Print the version |

Add `--verbose` before any command for debug logging. `doctor` prints the log file path.

## How It Works

This bot looks at pixels and listens to sound, and it presses the keys to cast and loot. It does not read memory, inject code, inject network traffic, or rely on an addon.

1. **Cast**: It casts using your specified cast key. Each key press is simulated with a `key_hold_ms` timer.
2. **Detect bobber**: WoW draws a gold gear sprite over the bobber when it is in interact
range. If you do not see the gold gear sprite above the bobber, that means the bobber is out of range for the interact key to work, so the bot will recast. The bot will scan for the sprite using template matching from OpenCV, and it matches it against the game window with a masked, mean-subtracted template match. If it doesn't find it, it will recast until it does. 
3. **Detect bite**: WoW plays one of its splash clips when a fish bites. The bot listens only to the process that owns the window you picked (and the processes it started), so music or a video elsewhere does not get in the way. The bot fingerprints the first 0.8 seconds of each as a log-mel spectrogram with the gain removed. If there's a match, the bot will simulate the interact key, and auto-loot should pick up your fish. After all that, the bot recasts.

## License

MIT. See [LICENSE](LICENSE).
