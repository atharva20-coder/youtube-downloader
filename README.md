# YouTube Downloader

A terminal-based YouTube downloader with search, batch download, and clip extraction — powered by [yt-dlp](https://github.com/yt-dlp/yt-dlp).

## Features

- **Search YouTube** — find videos by keyword and pick one to download
- **Download by URL** — paste any YouTube link and download it
- **Batch download** — queue multiple URLs and download them all
- **Clip extraction** — download only a specific time range (e.g. `1:30` to `4:00`)
- **Quality selection** — choose Best, 1080p, 720p, 480p, or Audio only
- **Custom output folder** — change the download directory at runtime

Downloads go to `~/Downloads/YouTube/` by default.

## Requirements

- Python 3.9+
- [ffmpeg](https://ffmpeg.org/) — required to merge video and audio streams

Install ffmpeg on macOS:

```bash
brew install ffmpeg
```

On Ubuntu/Debian:

```bash
sudo apt install ffmpeg
```

## Setup

### Option A — Automated (recommended)

```bash
chmod +x setup.sh
./setup.sh
```

This creates a virtual environment (`.venv`), installs `yt-dlp`, and confirms ffmpeg is available.

### Option B — Manual

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
# If you used setup.sh:
.venv/bin/python downloader.py

# Or activate the venv first:
source .venv/bin/activate
python downloader.py
```

You'll see an interactive menu:

```
╔════════════════════════════════════════╗
║     YouTube Downloader — Best Quality  ║
╚════════════════════════════════════════╝
  Output folder : /Users/<you>/Downloads/YouTube
  Quality       : 1080p Full HD

  [1] Search YouTube
  [2] Download by URL
  [3] Batch download (multiple URLs)
  [4] Change quality
  [5] Change output folder
  [0] Exit
```

### Downloading a clip

When choosing option `[2]` (Download by URL), you'll be asked:

```
  Download a clip? [y/N]: y
  Enter times as HH:MM:SS or MM:SS (leave blank for start/end of video)
  Clip start: 1:30
  Clip end  : 4:00
```

The file is saved with the time range appended to its name, e.g. `Video Title [1:30-4:00].mp4`.

### Quality options

| Option | Description |
|--------|-------------|
| `best` | Highest available resolution |
| `1080` | 1080p Full HD *(default)* |
| `720`  | 720p HD |
| `480`  | 480p |
| `audio`| Audio only (`.m4a`) |

## Project Structure

```
youtube_downloader/
├── downloader.py     # Main script
├── requirements.txt  # Python dependencies
├── setup.sh          # One-time setup script
└── README.md
```

## Dependencies

| Package | Purpose |
|---------|---------|
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | YouTube download engine |
| ffmpeg (system) | Merging video + audio streams |
