#!/usr/bin/env python3
"""
Guitar Hero macOS Support
=========================
Adds wired Xbox 360 guitar controller support to Clone Hero on macOS by reading
raw USB HID packets via libusb and forwarding button states as keystrokes.

See README.md for setup instructions.
See controllers.py for supported hardware and testing status.

RUN
  bash run.sh                  # normal launch (recommended)
  sudo python3 guitar-support.py          # manual launch with priority boost
  python3 guitar-support.py --scan        # list all USB devices
  python3 guitar-support.py --calibrate   # print raw axis values for whammy tuning

LATENCY BUDGET
  USB poll interval  : 1 ms  (USB Full Speed HID max)
  This bridge        : <1 ms  (tight loop, no sleeps, pre-alloc buffer)
  pynput/CGEvent     : ~0.5 ms
  Clone Hero frame   : ~8 ms  (120 fps) or ~16 ms (60 fps)
  ─────────────────────────────
  Total added latency: < 2 ms  (bottleneck is Clone Hero's frame rate)
"""

import sys
import os
import array
import argparse
import struct
import usb.core
import usb.util
import usb.backend.libusb1

_backend = usb.backend.libusb1.get_backend(find_library=lambda x: "/opt/homebrew/lib/libusb-1.0.0.dylib")

from pynput.keyboard import Key, Controller
from controllers import KNOWN_GUITARS

# ── Device ────────────────────────────────────────────────────────────────────
IFACE       = 0
EP_IN       = 0x81
EP_OUT      = 0x01
READ_SIZE   = 32

# 1 ms timeout = poll at USB Full Speed HID max rate (1000 Hz).
# The prior script used 100 ms — that alone added up to 100 ms of latency.
READ_TIMEOUT_MS = 1

# Human-readable messages for common USB error codes
_USB_ERR_MSGS = {
    2:  "USB device not found — is the guitar still plugged in?",
    5:  "USB I/O error — try a different cable or port",
    6:  "USB device handle closed unexpectedly",
    32: "USB pipe error — unplug and replug the guitar",
}

# ── Button bitmasks (16-bit: low byte = data[2], high byte = data[3]) ────────
BTN_DPAD_UP   = 0x0001   # Strum up
BTN_DPAD_DOWN = 0x0002   # Strum down
BTN_DPAD_LEFT = 0x0004
BTN_DPAD_RIGHT= 0x0008
BTN_START     = 0x0010
BTN_BACK      = 0x0020
BTN_LB        = 0x0100   # Orange fret
BTN_RB        = 0x0200   # Star power (tilt activates this bit on Xplorer)
BTN_A         = 0x1000   # Green fret
BTN_B         = 0x2000   # Red fret
BTN_X         = 0x4000   # Blue fret
BTN_Y         = 0x8000   # Yellow fret

# ── Whammy axis ───────────────────────────────────────────────────────────────
# On the X-plorer the whammy bar is the right stick Y axis (bytes 12-13, int16 LE).
# Neutral = 0x0000, fully pushed ~ 0x7FFF.
# Run --calibrate to verify these offsets on your specific unit.
WHAMMY_LO        = 12
WHAMMY_HI        = 13
WHAMMY_DEADZONE  = 4000   # suppress jitter below this raw value
WHAMMY_KEY       = 'w'    # set this as Whammy (keyboard) in Clone Hero

# ── Clone Hero keyboard mapping ───────────────────────────────────────────────
GUITAR_MAP = {
    BTN_A:         '1',        # Green
    BTN_B:         '2',        # Red
    BTN_Y:         '3',        # Yellow  (Y button = Yellow on GH guitars)
    BTN_X:         '4',        # Blue    (X button = Blue)
    BTN_LB:        '5',        # Orange
    BTN_DPAD_UP:   Key.up,     # Strum up
    BTN_DPAD_DOWN: Key.down,   # Strum down
    BTN_RB:        Key.space,  # Star power / overdrive
    BTN_START:     Key.enter,  # Pause
    BTN_BACK:      Key.esc,    # Back
}

# Pre-extract once to avoid dict overhead on every packet in the hot loop
_MAP_ITEMS = tuple(GUITAR_MAP.items())

# ── State ─────────────────────────────────────────────────────────────────────
keyboard      = Controller()
_prev_buttons = 0
_prev_whammy  = False


# ── Hot-path functions (called ~1000x/sec) ────────────────────────────────────

def _apply_buttons(data: array.array) -> None:
    global _prev_buttons
    buttons = data[2] | (data[3] << 8)
    changed = buttons ^ _prev_buttons
    if not changed:
        return                          # early exit — nothing to do
    for btn, key in _MAP_ITEMS:
        if changed & btn:
            if buttons & btn:
                keyboard.press(key)
            else:
                keyboard.release(key)
    _prev_buttons = buttons


def _apply_whammy(data: array.array) -> None:
    global _prev_whammy
    raw = data[WHAMMY_LO] | (data[WHAMMY_HI] << 8)
    if raw >= 0x8000:
        raw -= 0x10000          # sign-extend to int16
    active = raw > WHAMMY_DEADZONE
    if active == _prev_whammy:
        return
    if active:
        keyboard.press(WHAMMY_KEY)
    else:
        keyboard.release(WHAMMY_KEY)
    _prev_whammy = active


def release_all() -> None:
    for key in GUITAR_MAP.values():
        try:
            keyboard.release(key)
        except Exception:
            pass
    try:
        keyboard.release(WHAMMY_KEY)
    except Exception:
        pass


# ── Device setup ──────────────────────────────────────────────────────────────

def open_device():
    # Try each known guitar in order. Confirmed entries are listed first in
    # controllers.py, so a tested controller will always be preferred.
    for (vid, pid), entry in KNOWN_GUITARS.items():
        dev = usb.core.find(idVendor=vid, idProduct=pid, backend=_backend)
        if dev is not None:
            status = entry["status"]
            name   = entry["name"]
            if status == "confirmed":
                print(f"Found: {name}")
            else:
                print(f"Found: {name}")
                print(f"  Status: {status} — this controller has not been tested with this script.")
                print(f"  If it works (or doesn't), please open an issue on the GitHub repo.")
            notes = entry.get("notes")
            if notes:
                print(f"  Note: {notes}")
            return dev

    # Nothing found. Give the user actionable guidance before dumping the scan.
    print("No known guitar controller found.")
    print("")
    print("Make sure the guitar is plugged in via USB and try again.")
    print("If it is plugged in, it may not be in the supported list yet.")
    print("Scanning all connected USB devices to help identify it...")
    print("")
    mode_scan()
    print("")
    print("Look for your guitar in the list above.")
    print("If you see it, note the VID and PID values and open an issue on the GitHub repo.")
    print("If you don't see it at all, try a different USB cable or port.")
    sys.exit(1)


def setup_device(dev: usb.core.Device) -> None:
    try:
        dev.set_configuration()
    except usb.core.USBError:
        pass
    try:
        if dev.is_kernel_driver_active(IFACE):
            dev.detach_kernel_driver(IFACE)
    except (usb.core.USBError, NotImplementedError):
        pass
    usb.util.claim_interface(dev, IFACE)


# ── Modes ─────────────────────────────────────────────────────────────────────

def mode_scan() -> None:
    print(f"{'VID':>6}  {'PID':>6}  Manufacturer / Product")
    print("-" * 60)
    for dev in usb.core.find(find_all=True, backend=_backend):
        try:
            mfr  = usb.util.get_string(dev, dev.iManufacturer) if dev.iManufacturer else ""
            prod = usb.util.get_string(dev, dev.iProduct)      if dev.iProduct      else ""
        except Exception:
            mfr, prod = "", ""
        entry = KNOWN_GUITARS.get((dev.idVendor, dev.idProduct))
        tag = f"  <- {entry['name']} [{entry['status']}]" if entry else ""
        print(f"0x{dev.idVendor:04X}  0x{dev.idProduct:04X}  {mfr} {prod}{tag}")


def mode_calibrate() -> None:
    """Print raw axis values so you can verify whammy byte offsets."""
    print("Calibration mode. Move the whammy bar slowly and watch the values.")
    print("The axis that changes is your whammy. Ctrl-C to quit.\n")
    dev = open_device()
    setup_device(dev)
    buf = array.array('B', [0] * READ_SIZE)
    prev = None
    while True:
        try:
            n = dev.read(EP_IN, buf, timeout=READ_TIMEOUT_MS)
            if n >= 14 and buf[0] == 0x00 and buf[1] == 0x14:
                lx = struct.unpack_from('<h', buf, 6)[0]
                ly = struct.unpack_from('<h', buf, 8)[0]
                rx = struct.unpack_from('<h', buf, 10)[0]
                ry = struct.unpack_from('<h', buf, 12)[0]
                cur = (lx, ly, rx, ry)
                if cur != prev:
                    print(f"  LX={lx:+6d}  LY={ly:+6d}    RX={rx:+6d}  RY={ry:+6d}")
                    prev = cur
        except usb.core.USBError as e:
            if e.errno not in (None, 110):
                raise


def mode_run() -> None:
    # Elevate process priority. With sudo reaches -20 (highest on macOS).
    # Without sudo reaches ~-10. Either way, better than the default 0.
    for level in (-20, -10):
        try:
            os.nice(level)
            label = "maximum (nice -20)" if level == -20 else "elevated (nice -10)"
            print(f"Process priority: {label}")
            if level == -10:
                print("  Tip: run with sudo for maximum priority.")
            break
        except PermissionError:
            if level == -10:
                print("Could not raise process priority.")

    dev = open_device()
    print("Configuring device...")
    setup_device(dev)
    print("")
    print("Ready. Open Clone Hero now — your guitar should work.")
    print("Keep this window open while you play. Press Ctrl-C to stop.")
    print("")

    # Pre-allocate buffer — avoids heap allocation and GC pressure in the hot loop
    buf = array.array('B', [0] * READ_SIZE)
    consecutive_errors = 0

    while True:
        try:
            n = dev.read(EP_IN, buf, timeout=READ_TIMEOUT_MS)

            if n < 4:
                continue

            # XInput wired report: type byte=0x00, size byte=0x14
            if buf[0] != 0x00 or buf[1] != 0x14:
                continue

            _apply_buttons(buf)
            _apply_whammy(buf)
            consecutive_errors = 0

        except usb.core.USBError as e:
            errno = e.errno

            if errno in (None, 110):
                # Timeout — normal when no buttons are held. Never sleep here.
                continue

            if errno == 19:
                print("\nDevice unplugged.")
                break

            consecutive_errors += 1
            msg = _USB_ERR_MSGS.get(errno, f"USB error {errno}")
            sys.stderr.write(f"{msg} (x{consecutive_errors})\n")
            if consecutive_errors > 100:
                print("Too many USB errors in a row.")
                print("Try unplugging and replugging the guitar, or use a different USB cable or port.")
                break


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Guitar Hero macOS Support — Xbox 360 guitar controller bridge for Clone Hero"
    )
    parser.add_argument("--scan",      action="store_true",
                        help="List all USB devices and exit")
    parser.add_argument("--calibrate", action="store_true",
                        help="Print raw axis values to tune whammy offsets")
    args = parser.parse_args()

    try:
        if args.scan:
            mode_scan()
        elif args.calibrate:
            mode_calibrate()
        else:
            mode_run()
    except KeyboardInterrupt:
        print("\n👋  Stopped.")
    finally:
        release_all()


if __name__ == "__main__":
    main()