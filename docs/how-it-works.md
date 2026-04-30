# How it works

Technical reference for Guitar Hero macOS Support.

---

## Why this is necessary

macOS supported Xbox controllers up through macOS Big Sur (11). Apple removed that support in macOS Monterey (12.0), released in 2021. There is no official replacement driver, and Microsoft has not released one for macOS.

The standard way to use a USB controller on macOS is through the OS's HID subsystem, which requires a kernel driver. Without the driver, the controller is visible as a USB device but produces no input events. Clone Hero looks for input through the standard macOS APIs and sees nothing.

---

## What this program does instead

```
Guitar (USB) -> pyusb / libusb (raw USB, no OS driver) -> Python -> pynput keystrokes -> Clone Hero
```

Instead of a driver, this program uses `libusb` to claim the USB device directly, bypassing the macOS HID subsystem entirely. It reads raw USB interrupt packets from the guitar at up to 1000 Hz, parses the button and whammy state out of each packet, and sends keystrokes via `pynput`. Clone Hero sees a keyboard, not a controller.

Clone Hero supports full keyboard rebinding, so this works without ay modification to the game.

---

## USB packet format

The Xbox 360 wired controller protocol is a Microsoft proprietary format called XInput. Each packet is a fixed-size USB interrupt transfer. For wired controllers the report looks like:

```
Offset  Size  Description
------  ----  -----------
0       1     Report type (0x00 for standard input)
1       1     Report size (0x14 = 20 bytes)
2-3     2     Button bitmask (16-bit little-endian)
4       1     Left trigger (unused on guitars)
5       1     Right trigger (unused on guitars)
6-7     2     Left stick X (int16 LE)
8-9     2     Left stick Y (int16 LE)
10-11   2     Right stick X (int16 LE)
12-13   2     Right stick Y (int16 LE) -- whammy bar on X-plorer
```

The program checks `buf[0] == 0x00` and `buf[1] == 0x14` before processing each packet to reject non-input reports.

**Button bitmask (bytes 2-3):**

| Bit    | Xbox label | Guitar Hero mapping |
|--------|------------|---------------------|
| 0x0001 | D-pad up   | Strum up |
| 0x0002 | D-pad down | Strum down |
| 0x0010 | Start      | Pause |
| 0x0020 | Back       | Back |
| 0x0100 | LB         | Orange fret |
| 0x0200 | RB         | Star power (also triggered by tilt on X-plorer) |
| 0x1000 | A          | Green fret |
| 0x2000 | B          | Red fret |
| 0x4000 | X          | Blue fret |
| 0x8000 | Y          | Yellow fret |

---

## Whammy bar

On the X-plorer the whammy bar maps to the right stick Y axis (bytes 12-13), encoded as a signed 16-bit little-endian integer. Neutral (bar not pressed) is near zero. Fully depressed reads approximately +32767 (0x7FFF).

The program treats whammy as binary: above a deadzone threshold it sends a key press, below it sends a key release. The deadzone (`WHAMMY_DEADZONE = 4000`) suppresses noise from the resting position.

Other guitar models may use different axis byte offsets for the whammy bar. Run `guitar-support.py --calibrate` to print all four axis values in real time and identify which one changes when you move the whammy bar.

---

## libusb and why it must be arm64

pyusb is a Python wrapper around libusb, a C library for raw USB access. On Apple Silicon, all native code must be compiled for `arm64`. If you install libusb from an Intel Homebrew prefix (e.g. under `/usr/local/`) or via Rosetta, pyusb will fail to load it when running under a native arm64 Python.

The script hardcodes the libusb path to `/opt/homebrew/lib/libusb-1.0.0.dylib` because pyusb's automatic library detection does not reliably resolve Homebrew paths on Python 3.13+.

To verify your libusb is correct:
```
file /opt/homebrew/lib/libusb-1.0.0.dylib
# should print: Mach-O 64-bit dynamically linked shared library arm64
```

---

## Latency

The main loop runs with no `sleep()` calls. The only intentional wait is the USB read timeout, set to 1 ms. This matches the USB Full Speed HID poll interval — the fastest the hardware can deliver packets.

```
USB poll interval:  1 ms   (hardware maximum for USB Full Speed HID)
This bridge:        <1 ms  (tight loop, pre-allocated buffer, no GC pressure)
pynput / CGEvent:   ~0.5 ms
Clone Hero frame:   ~8 ms  (120 fps) or ~16 ms (60 fps)
-------------------------------------------------
Total added latency: < 2 ms  (bottleneck is Clone Hero's frame rate)
```

Running with `sudo` elevates the process to `nice -20` (highest priority on macOS), reducing the chance of the poll loop being delayed by other processes. Without `sudo` the process reaches approximately `nice -10`, which is still better than the default of 0.

---

## Accessibility permission

`pynput` sends keystrokes via the macOS `CGEvent` API. Since macOS Mojave (10.14), applications must have Accessibility permission to post events to other processes. This is a macOS security restriction and cannot be bypassed or automated. The permission must be granted manually in System Settings once per terminal application.

If Accessibility permission is missing, `pynput` will not raise an error — it will silently fail to deliver keystrokes to Clone Hero.
