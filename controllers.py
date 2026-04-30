# controllers.py
# Known Xbox 360 guitar controller USB VID/PID entries.
#
# HOW THIS FILE WORKS
# -------------------
# guitar-support.py imports KNOWN_GUITARS and iterates it on startup to find
# a connected controller. Add new entries here as testers confirm them.
#
# Each entry maps (VID, PID) to a dict with three keys:
#   name   - human-readable controller name
#   status - "confirmed" | "unverified"
#   notes  - any known quirks, or None
#
# TESTING STATUS
# --------------
# Only the RedOctane X-plorer (0x1430 / 0x4748) has been tested with this
# script on macOS Apple Silicon and Python v3.13.7 in a venv). 
# Every other entry is sourced from the Linux kernel xpad.c driver or 
# community hardware databases and has NOT been run through this code.
#
# If you test a controller listed here, open an issue on the GitHub repo and
# report whether it worked, the output of --scan, and your macOS version.
# That's all it takes to move an entry from "unverified" to "confirmed".
#
# PACKET FORMAT ASSUMPTION
# ------------------------
# This script parses the standard XInput wired report:
#   buf[0] == 0x00, buf[1] == 0x14
#   Buttons: bytes 2-3 (16-bit little-endian bitmask)
#   Whammy:  bytes 12-13 (int16 LE, right stick Y axis)
#
# This format is consistent across wired Xbox 360 guitars based on community
# documentation, but whammy axis byte offsets may differ between models.
# Run --calibrate to verify on your specific unit.
#
# WIRELESS GUITARS — OUT OF SCOPE
# --------------------------------
# Wireless Xbox 360 guitars communicate via a dumb proprietary Microsoft RF dongle
# (the Xbox 360 Wireless Gaming Receiver). That protocol is entirely separate
# from wired USB HID and is not supported by this script. Only wired USB
# connections will work.
#
# GUITAR HERO vs ROCK BAND GUITARS
# ---------------------------------
# Rock Band guitars (Harmonix/Mad Catz) share the same XInput USB protocol as
# Guitar Hero guitars at the packet level, but button layouts differ. The fret
# mapping in guitar-support.py is tuned for Guitar Hero button assignments.
# Rock Band controllers may require remapping in Clone Hero's settings.
#
# CONTROLLERS WITH NO KNOWN VID/PID
# -----------------------------------
# The following Xbox 360-era guitar game titles had bundled controllers, but
# their wired USB VID/PID values are not publicly documented or confirmed.
# If you own one of these and run --scan, open an issue with the output.
#
#   Guitar Hero: Aerosmith (X360 guitar)
#   Guitar Hero World Tour (X360 guitar)
#   Guitar Hero: Metallica (X360 guitar)
#   Guitar Hero: Smash Hits (X360 guitar)
#   Guitar Hero 5 (X360 guitar)
#   Band Hero (X360 guitar)
#   Guitar Hero: Van Halen (X360 guitar)
#   Guitar Hero: Warriors of Rock (X360 guitar)
#   The Beatles: Rock Band (X360 guitar)
#   Lego Rock Band (X360 guitar)
#   Green Day: Rock Band (X360 guitar)
#   Rock Revolution (X360 guitar)
#
# Most of these reused existing guitar hardware from earlier titles. If you
# have one, run --scan and compare against confirmed entries above — it may
# already be in the list under a different title name.

KNOWN_GUITARS = {
    # ── Confirmed ─────────────────────────────────────────────────────────────

    (0x1430, 0x4748): {
        "name":   "RedOctane X-plorer (Guitar Hero II, wired)",
        "status": "confirmed",
        "notes":  "Whammy on right stick Y axis, bytes 12-13. Tilt activates RB (star power).",
    },

    # ── Unverified — sourced from Linux kernel xpad.c ─────────────────────────
    # These are recognised by the Linux kernel driver as Xbox 360 devices.
    # Packet format should be compatible, but none have been run through this
    # script on macOS. Test and report results.

    (0x1bad, 0x0002): {
        "name":   "Harmonix Rock Band Guitar (Xbox 360, wired)",
        "status": "unverified",
        "notes":  "Rock Band button layout — fret order differs from Guitar Hero. "
                  "Remapping in Clone Hero settings will be needed.",
    },

    (0x1bad, 0x0003): {
        "name":   "Harmonix Rock Band Drumkit (Xbox 360, wired)",
        "status": "unverified",
        "notes":  "Drum controller — this script maps guitar fret buttons only. "
                  "Drums will likely not behave correctly without code changes.",
    },

    (0x1430, 0x474C): {
        "name":   "RedOctane Les Paul (Guitar Hero III+, wired)",
        "status": "unverified",
        "notes":  "Same manufacturer as the X-plorer. Packet format expected to match, "
                  "but whammy axis offset unconfirmed — run --calibrate.",
    },

    (0x1430, 0xF801): {
        "name":   "RedOctane Controller (Guitar Hero 5 / Warriors of Rock era, wired)",
        "status": "unverified",
        "notes":  None,
    },
}
