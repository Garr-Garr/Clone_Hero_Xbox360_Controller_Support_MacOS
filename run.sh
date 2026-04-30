#!/usr/bin/env bash
# run.sh
# Launches Guitar Hero macOS Support. Run this in a terminal window before
# opening Clone Hero. Keep the terminal open while you play -- closing it stops the program.
#
# sudo is used to elevate process priority to nice -20 (highest on macOS),
# which reduces the chance of the program being starved by other processes.
# Without sudo it still works, but runs at a lower priority.
#
# Pass --scan or --calibrate to use those modes instead:
#   bash run.sh --scan
#   bash run.sh --calibrate

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

if [ ! -f "$SCRIPT_DIR/.venv/bin/activate" ]; then
    echo "Virtual environment not found. Run install.sh first."
    exit 1
fi

source "$SCRIPT_DIR/.venv/bin/activate"
echo "Starting... (you may be asked for your Mac password — this is normal)"
exec sudo "$SCRIPT_DIR/.venv/bin/python3" "$SCRIPT_DIR/guitar-support.py" "$@"
