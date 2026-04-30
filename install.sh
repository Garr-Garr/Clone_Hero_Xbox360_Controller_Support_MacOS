#!/usr/bin/env bash
# install.sh
# One-time setup for Guitar Hero macOS Support on Apple Silicon.
# Run this once before using the program. Safe to re-run.
set -e

echo ""
echo "Guitar Hero macOS Support -- Setup"
echo "==================================="
echo ""

# ── 1. Verify Apple Silicon ──────────────────────────────────────────────────
arch=$(uname -m)
if [ "$arch" != "arm64" ]; then
    echo "WARNING: This script targets Apple Silicon (arm64). Detected: $arch"
    echo ""
    echo "If you are on an Intel Mac, the libusb path will differ."
    echo "After setup, update this line in guitar-support.py:"
    echo "  find_library=lambda x: \"/opt/homebrew/lib/libusb-1.0.0.dylib\""
    echo "to:"
    echo "  find_library=lambda x: \"/usr/local/lib/libusb-1.0.0.dylib\""
    echo ""
fi

# ── 2. Check for Python 3 ────────────────────────────────────────────────────
if ! command -v python3 &>/dev/null; then
    echo "ERROR: python3 not found."
    echo ""
    echo "Install Python 3 from: https://www.python.org/downloads/"
    echo "Then re-run this script."
    exit 1
fi

python_version=$(python3 --version 2>&1)
echo "Found: $python_version"

# ── 3. Check for Homebrew ────────────────────────────────────────────────────
if ! command -v brew &>/dev/null; then
    echo ""
    echo "ERROR: Homebrew not found. Homebrew is required to install libusb."
    echo ""
    echo "Install Homebrew by running this command in a terminal:"
    echo '  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
    echo ""
    echo "Then re-run this script."
    exit 1
fi

echo "Found: Homebrew $(brew --version | head -1)"

# ── 4. Install libusb ────────────────────────────────────────────────────────
echo ""
echo "Installing libusb..."
brew install libusb

# ── 5. Verify libusb is arm64 ────────────────────────────────────────────────
dylib="/opt/homebrew/lib/libusb-1.0.0.dylib"

if [ ! -f "$dylib" ]; then
    echo ""
    echo "ERROR: libusb not found at $dylib after installation."
    echo "Check your Homebrew setup: brew doctor"
    exit 1
fi

if ! file "$dylib" | grep -q "arm64"; then
    echo ""
    echo "ERROR: libusb at $dylib is not an arm64 binary."
    echo "This usually means Homebrew itself is running under Rosetta."
    echo "Check: arch -arm64 brew install libusb"
    exit 1
fi

echo "Verified: libusb is arm64 ($dylib)"

# ── 6. Create Python virtual environment ─────────────────────────────────────
echo ""
echo "Creating Python virtual environment..."
python3 -m venv .venv
source .venv/bin/activate

# ── 7. Install Python dependencies ───────────────────────────────────────────
echo "Installing Python dependencies (pyusb, pynput)..."
pip install --quiet pyusb pynput
echo "Dependencies installed."

# ── 8. Accessibility permission reminder ─────────────────────────────────────
echo ""
echo "========================================================"
echo "  MANUAL STEP REQUIRED"
echo ""
echo "  macOS blocks keystroke injection without permission."
echo "  You must grant Accessibility access to your terminal:"
echo ""
echo "  System Settings -> Privacy & Security -> Accessibility"
echo "  -> Click the + button -> Add your terminal app"
echo ""
echo "  Terminal.app:  add /Applications/Utilities/Terminal.app"
echo "  iTerm2:        add /Applications/iTerm.app"
echo "  VS Code:       add /Applications/Visual Studio Code.app"
echo ""
echo "  Without this step, keypresses will not reach Clone Hero."
echo "========================================================"
echo ""
echo "Setup complete. Run with: bash run.sh"
echo ""
