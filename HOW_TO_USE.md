# AutoCastAndReel: how to use it (Windows)

Written from the code and README in this folder. AutoCastAndReel is **not a WoW addon**. It is a separate
Python program that looks at the game window, listens to the game's sound and presses your keys.
Nothing is installed inside WoW, so there is nothing to enable in the AddOns list.

What it does, once started: cast, find the gold gear icon over the bobber, listen for the splash sound,
press Interact (auto-loot picks up the fish), recast, repeat until you press Stop.

Setup is not literally one click. You do the in-game settings once (Part 2), then each session is:
open the app, click Start, pick the game window.

**Risk:** automating gameplay violates Blizzard's terms of service and can get an account banned. The README
says Warden may scan window titles and process names. Test on an account you can afford to lose.

---

## Part 1. Run the program (one time per session)

1. Open PowerShell.
2. Go to the project folder:

       cd "D:\Coding Projects\AutoCastAndReel"

3. First time only, make a virtual environment and install the program:

       python -m venv .venv
       .\.venv\Scripts\python -m pip install -e .

4. Check this PC is compatible. Every line should say `ok`:

       .\.venv\Scripts\python -m autocastandreel doctor

5. Open the window. The README says Windows may need **admin mode**, so open PowerShell with
   *Run as administrator* first if keys do not reach the game:

       .\.venv\Scripts\python -m autocastandreel gui

The window is titled "AutoCastAndReel <version>" and has two tabs: **Setup** and **Fish**.

## Part 2. Set up WoW (once)

1. *Options > Gameplay > Controls*: turn on **Auto Loot**. Without it the fish is never picked up.
2. *Options* (Escape menu): turn on **Enable Interact Key**, and bind **Interact with Target** to `f`. In WoW: Forever this is what makes the gold gear appear over the bobber without the mouse; without it the gear only shows on mouse-over and the bot cannot see it. (Found in testing on 12/6; `/console SoftTargetInteractRange` did not help.)
3. Put **Fishing** on an action bar slot bound to `1`.
4. Type this in chat once: `/console SoftTargetIconGameObject 1`. It shows the gold gear icon over your bobber. The bot finds the bobber by this icon, so it cannot work without it.
5. *Options > Sound*: set **Ambience** and **Music** to 0, keep **Sound Effects** up. The bot listens for the splash.
6. Optional lure: make a macro `/use Shiny Bauble` then `/use 16`, put it on an action bar key, and enter that key as **Lure key** on the Setup tab.

If your keys are not `1` and `f`, enter yours in the **Cast key** and **Interact key** boxes on the
Setup tab and click **Save keys**.

## Part 3. Fish (each session)

1. In WoW, stand at the water with a fishing pole equipped and the camera aimed at where the bobber will land.
2. In the AutoCastAndReel window, open the **Fish** tab and click **Start**.
3. A list of open windows appears, each with its icon, title and a snapshot. Pick **World of Warcraft**.
4. If Start shows a red or orange message instead (a missing permission or setting), fix what it names and click Start again.
5. Click into the WoW window and keep it focused. By default the bot **pauses whenever the game is not the focused window**.
6. The first cast measures the icon. Make sure the gear icon sits inside the **green Bobber Detection Zone (BDZ)** on the preview. Drag the zone's corners to shrink it around where the bobber lands. A smaller zone is found faster. After that, do not move the camera.
7. Watch the **Did / Next** lines and the log. A working loop reads: cast, gear icon found, splash heard, Interact pressed, loot, recast.
8. Click **Stop** to end. A session time limit (minutes, 0 = never) can be set on the Setup tab.

## Optional: fish while using other windows

On the Setup tab tick **Fish while I use another window**. In WoW, turn on **Sound in Background**
(*Options > Audio*). On each splash the bot brings the game forward, presses Interact, loots, recasts
and returns focus to your other window. This takes a few seconds per fish, and anything you type in that
time goes to the game. Do not minimize the game.

## If it does not work

| Symptom | Likely cause |
|---|---|
| Casts but never finds the bobber ("icon" timeouts) | Step 4 of Part 2 not done, bobber outside the green BDZ, or the camera moved |
| Finds the bobber but never reels in | Splash not heard: Sound Effects too low, wrong window picked, or lower the **Bite threshold** on the Setup tab (default 0.66) |
| Reels in but never loots | Auto Loot is off |
| Nothing happens in the game | Keys not reaching WoW: run PowerShell as administrator, and keep the game focused |
| Keeps pausing | The game is not the focused window and background mode is off |

The log file location is the first line of `AutoCastAndReel doctor`.

## Honest limits

The bite-sound and icon thresholds were tuned on the original author's setup. Your resolution, UI scale
and sound mix may need small adjustments. The bot has been unit-tested (25 tests pass) but has **not** been
run against the live game by me.
