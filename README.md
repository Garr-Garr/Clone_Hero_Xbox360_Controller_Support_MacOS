# Guitar Hero macOS Support

Adds wired Xbox 360 guitar controller support to Clone Hero on macOS. Apple
dropped Xbox 360 controller support in macOS Monterey (12+). This program
reads the guitar directly over USB and sends keystrokes that Clone Hero picks
up as input.

This is a command-line program that runs in a terminal window in the
background. You start it before launching Clone Hero, leave it running while
you play, and close it when you are done.

---

## Supported hardware

| Controller | Status |
|---|---|
| RedOctane X-plorer (Guitar Hero II, wired USB) | Confirmed working |
| Harmonix Rock Band Guitar (wired USB) | Unverified |
| RedOctane Les Paul (Guitar Hero III+, wired USB) | Unverified |
| Other wired Xbox 360 guitars | Unknown |

Only the X-plorer has been tested. All other entries are best guesses based on
publicly available USB device databases. If you test another controller, see
[Contributing](#contributing) below.

Wireless guitars are not supported. They use a (sad) proprietary Microsoft RF dongle
that is a completely different protocol from wired USB.

---

## Getting the project

**Download:**
1. Click the green **Code** button at the top of this GitHub page
2. Choose **Download ZIP**
3. Unzip the downloaded file — this creates a `clone_hero` folder on your Mac

**Open a terminal and navigate to the folder:**
1. Open **Spotlight** (Cmd+Space) and search for **Terminal**, then press Enter
2. Type `cd ` (with a space after it), then drag the `clone_hero` folder from Finder into the Terminal window
3. Press Enter

You are now in the right folder and ready to run the commands below.

---

## Requirements

- macOS 12 (Monterey) or later, Apple Silicon (M-series)
- A wired Xbox 360 guitar controller connected via USB
- Python 3 — if you do not have it, download it from https://www.python.org/downloads/
- Homebrew — if you do not have it, install it from https://brew.sh

---

## Install

Run this once. You do not need to repeat it.

```
bash install.sh
```

The script will:
1. Check that Python 3 and Homebrew are installed
2. Install libusb (required to talk to the USB device directly)
3. Create a self-contained Python environment in `.venv/`
4. Install the required Python packages

At the end it will prompt you to complete one manual step — granting
Accessibility permission. **This step cannot be automated.** Without it,
keystrokes will not reach Clone Hero.

**Accessibility permission:**
```
System Settings -> Privacy & Security -> Accessibility
-> click + -> add your terminal app
```

Which terminal app to add depends on how you run the program. If you use
Terminal.app, add that. If you use iTerm2 or VS Code's built-in terminal,
add those instead. If you skip this step, the program will start but Clone Hero
will not see any input.

---

## Run

Plug in the guitar first, then run:

```
bash run.sh
```

The script will ask for your Mac password. This is normal — it lets the program
run at high priority so your inputs are never delayed. Your password is not
stored anywhere.

Leave the terminal window open while you play. The program stops when you close
it or press Ctrl-C.

**Other modes:**

```
bash run.sh --scan        # list all USB devices (use this to identify an unknown controller)
bash run.sh --calibrate   # print raw axis values to verify whammy offsets
```

---

## Clone Hero key bindings

The program sends these keys. Map them in Clone Hero under Settings -> Controls:

| Input | Key |
|---|---|
| Green fret | `1` |
| Red fret | `2` |
| Yellow fret | `3` |
| Blue fret | `4` |
| Orange fret | `5` |
| Strum up | Up arrow |
| Strum down | Down arrow |
| Star power | Space |
| Pause | Enter |
| Back | Escape |
| Whammy | `W` |

Whammy is binary (on/off past a threshold), not analog.

---

## Troubleshooting

**How do I know it's working?**
Open a text editor (like Notes or TextEdit) and click into it. Press any fret
button on the guitar — you should see a number appear (`1` through `5`). If
you see numbers appearing, the program is working correctly and you can open
Clone Hero.

**No controller found at startup**
The program will automatically print a list of all connected USB devices. Look
for your guitar in the list. If it appears, its VID/PID is not yet in
`controllers.py` — add an entry following the existing format.

**Keystrokes not reaching Clone Hero**
Check the Accessibility permission. Each terminal app needs its own entry.
VS Code's terminal needs a separate entry from Terminal.app.

**libusb error or wrong architecture**
Run `file /opt/homebrew/lib/libusb-1.0.0.dylib` and confirm it says `arm64`.
If it does not, your Homebrew installation may be running under Rosetta.

**Access denied / USB permission error**
Run via `bash run.sh` — the script uses `sudo` automatically. If you launched
manually, prefix with `sudo`.

---

## Contributing

The controller support list is community-maintained. To add or confirm a
controller:

1. Plug in your guitar and run `bash run.sh --scan`
2. Note the `VID` and `PID` values next to your device
3. Try running it. Note what works and what does not.
4. Open an issue on the GitHub repo with: controller name, VID/PID, scan
   output, macOS version, and whether it worked.

`controllers.py` contains the full list. Each entry includes the testing status
and any known quirks.

---

## How it works

See [docs/how-it-works.md](docs/how-it-works.md) for the technical details.
