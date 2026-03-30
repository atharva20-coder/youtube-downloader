#!/usr/bin/env bash
# One-time setup: creates venv, installs yt-dlp, checks for ffmpeg

set -e
cd "$(dirname "$0")"

echo "==> Creating virtual environment..."
python3 -m venv .venv

echo "==> Installing yt-dlp..."
.venv/bin/pip install --quiet --upgrade pip
.venv/bin/pip install --quiet yt-dlp

echo ""
if command -v ffmpeg &>/dev/null; then
    echo "✓ ffmpeg found: $(ffmpeg -version 2>&1 | head -1)"
else
    echo "⚠ ffmpeg not found — required to merge video+audio."
    echo "  Install via: brew install ffmpeg"
fi

echo ""
echo "Setup complete. Run the downloader with:"
echo "  .venv/bin/python downloader.py"
echo "  or: source .venv/bin/activate && python downloader.py"
