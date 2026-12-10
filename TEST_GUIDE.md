# AutoCastAndReel: test and verification guide

Companion to HOW_TO_USE.md. This one tells you what to look at to confirm each part works, using the
exact messages the code prints. Nothing here has been run against the live game by me, so the pass
criteria come from the code and its comments, not from observed results.

Launch: `cd "D:\Coding Projects\AutoCastAndReel"` then `<python> -m autocastandreel gui`
(run PowerShell as administrator if keys do not reach WoW).

## Where to look while testing

| On screen | What it tells you |
|---|---|
| State badge | IDLE, CASTING, WAIT_BITE, INTERACT, PAUSED, STOPPED |
| **Did / Next** lines | What the bot just did and what it is waiting for |
| Stats line | `casts N, catches N, misses N, bites N, mm:ss` |
| Live picture + green Bobber Detection Zone (BDZ) | What the bot sees; the gear icon must be inside the zone |
| Score graph | Bite-score over time against the threshold line (default 0.66) |
| Log pane (right) | One line per event; the strings below are exact |
| Log file | First line of `AutoCastAndReel doctor` shows its path |

## Stage A. App starts (no game needed)

1. Window opens, title reads "AutoCastAndReel <version>", tabs **Setup** and **Fish** exist. PASS/FAIL
2. Setup tab: change Cast key to `2`, click **Save keys**. It should say "saved". Change back to `1` and save again. PASS/FAIL
3. Fish tab: click **Start** with WoW closed. A window list opens without WoW in it, or a message appears beside the button. It must not crash. PASS/FAIL
4. Enter a bad key such as `ab` and Save. Expect an error text, not a crash ("unsupported key ... use a letter, digit, F1-F12, or space"). PASS/FAIL

## Stage B. Bobber detection (vision)

Setup: WoW open, at water, `/console SoftTargetIconGameObject 1` typed, pole equipped, camera still.

1. Click Start, pick the WoW window. Expect `Pressed 1 to cast` in the log. PASS/FAIL
2. Within 4 s of the bobber landing, expect one of:
   - `Measured the gear icon at N px (score X)` on the first cast, then `Gear icon detected at (x, y), score X` on later casts.
   - Pass criteria from the code: a real gear scores about **0.80 to 0.95**. Below 0.75 is treated as not found.
3. Failure strings:
   - `No gear icon within 4 s; recasting`: icon not visible. Check the console command, that the bobber is inside the green BDZ, and that the UI scale is not hiding the icon. Two of these in a row make the bot re-measure the icon size.
4. Resolution note: the code says 1080p draws the icon at about 21 px and 720p is out of scope. Record your resolution. PASS/FAIL

## Stage C. Bite detection (audio)

1. After the icon is found the state is WAIT_BITE. Wait for a real bite.
2. Expect `Heard the splash (score X, clip NAME)` with X at or above the threshold (default 0.66). PASS/FAIL
3. If a fish bites and the bot does nothing, look for `Best match so far X (clip); threshold 0.66` lines:
   - X just under 0.66: lower **Bite threshold** on the Setup tab a little (try 0.60) and save. It applies from the next Start.
   - X near 0 or no clip name: the bot heard only silence. Check that WoW's Sound Effects are up and the right window was picked.
4. False bites: if `Heard the splash` fires with no fish, raise the threshold. Note the scores.
5. `No splash within 30 s; recasting` is normal now and then. It is the cast timeout. PASS/FAIL

## Stage D. Reel in and loot

1. After a bite expect `Pressed f to interact` within about 0.5 to 2 s (the random pause between actions). PASS/FAIL
2. The fish should land in your bags automatically (Auto Loot). Stats `catches` rises by one. PASS/FAIL
3. `Bobber still there 3 s after Interact; recasting` means the loot failed: Interact key not bound to `f`, Auto Loot off, or the click missed. `misses` rises.
4. Then the bot should cast again with `Pressed 1 to cast`. PASS/FAIL

## Stage E. Full loop soak test

1. Let it run 15 minutes (or set **Stop after** on the Setup tab to 15 and Save).
2. Write down from the stats line: casts, catches, misses, bites, elapsed.
3. Healthy looks like: catches close to bites, misses low. Rough pass line to start from: **at least 8 catches out of 10 bites, no stuck states, no crash**. (This is my suggested bar, not one from the code.)
4. Check the bot stops cleanly with **Stop** and the state shows STOPPED.
5. Switch to another window for 30 s with background mode off. State should show PAUSED and no keys should reach other windows. PASS/FAIL
6. Optional: tick **Fish while I use another window**, turn on **Sound in Background** in WoW, and repeat. Each fish should briefly pull the game forward, then return focus. PASS/FAIL

## Record sheet

| Stage | Result | Notes (scores, log lines, resolution, key settings) |
|---|---|---|
| A | | |
| B | | |
| C | | |
| D | | |
| E | | casts / catches / misses / bites / minutes: |

## What to send me

The Stage E numbers, the last 30 lines of the log pane, and any line in the table above that failed.
The log file under `%LOCALAPPDATA%\AutoCastAndReel\AutoCastAndReel\Logs\AutoCastAndReel.log` has the full history.

## Suggestions to consider (mine, from reading the code)

1. **Ban risk.** The README warns that automating gameplay can get an account banned. I will not help hide the bot
   from anti-cheat, so the process name is unchanged. The window title was renamed to the app's name only.
2. **Randomness is off by default.** The `[behavior]` section (breaks, reaction delay, skipped bites, key-hold jitter)
   is all zeros. Fishing non-stop at fixed timing for hours is the most bot-like pattern. Turning some on is a
   judgment call about risk versus catch rate.
3. **Thresholds** (icon 0.75, bite 0.66) were tuned on the author's machine. Record scores from Stages B and C first,
   then adjust, rather than guessing.
4. **One-click goal.** The window picker appears on every Start and is not saved. Remembering the last pick would get
   closer to one click, but the README says that was deliberate. It would need a code change.
5. **Version.** The title shows `1.4.1.dev3...`, not 1.0. A `v1.0.0` git tag would fix that if you want the 1.0 label.
