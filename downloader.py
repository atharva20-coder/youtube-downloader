#!/usr/bin/env python3
"""
YouTube Downloader — highest quality available, with full audio.
Supports direct URL, search, batch download, and clip (time range) extraction.
"""

import sys
import subprocess
from pathlib import Path

try:
    import yt_dlp
    from yt_dlp.utils import download_range_func  # type: ignore
except ImportError:
    print("Installing yt-dlp...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "yt-dlp"])
    import yt_dlp
    from yt_dlp.utils import download_range_func  # type: ignore


DOWNLOAD_DIR = Path.home() / "Downloads" / "YouTube"
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Default: 1080p Full HD
QUALITY = "1080"


# ─── Helpers ──────────────────────────────────────────────────────────────────

def duration_str(seconds: int) -> str:
    h, rem = divmod(int(seconds), 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def progress_hook(d: dict):
    if d["status"] == "downloading":
        pct = d.get("_percent_str", "?%").strip()
        speed = d.get("_speed_str", "?").strip()
        eta = d.get("_eta_str", "?").strip()
        print(f"\r  Downloading: {pct}  Speed: {speed}  ETA: {eta}   ", end="", flush=True)
    elif d["status"] == "finished":
        print(f"\r  Download complete. Merging audio/video...          ")
    elif d["status"] == "error":
        print(f"\n  Error during download.")


# ─── Format selection ─────────────────────────────────────────────────────────

FORMAT_MAP = {
    "best":  "bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best",
    "1080":  "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=1080]+bestaudio/best[height<=1080]/best",
    "720":   "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=720]+bestaudio/best[height<=720]/best",
    "480":   "bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=480]+bestaudio/best[height<=480]/best",
    "audio": "bestaudio[ext=m4a]/bestaudio",
}

QUALITY_LABELS = {
    "best":  "Best available (highest resolution)",
    "1080":  "1080p Full HD",
    "720":   "720p HD",
    "480":   "480p",
    "audio": "Audio only (m4a)",
}


def parse_time(t: str) -> float:
    """Convert HH:MM:SS or MM:SS or raw seconds string to float seconds."""
    parts = t.strip().split(":")
    parts = [float(p) for p in parts]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    return parts[0]


def get_ydl_opts(output_dir: Path, quality: str = "best",
                 clip_start: str = None, clip_end: str = None) -> dict:
    fmt = FORMAT_MAP.get(quality, FORMAT_MAP["best"])
    is_audio_only = quality == "audio"

    # Build output template — append time range to filename for clips
    if clip_start or clip_end:
        label = f"[{clip_start or '0'}-{clip_end or 'end'}]"
        tmpl = str(output_dir / f"%(title)s {label}.%(ext)s")
    else:
        tmpl = str(output_dir / "%(title)s.%(ext)s")

    opts = {
        "format": fmt,
        "outtmpl": tmpl,
        "merge_output_format": "mp4" if not is_audio_only else "m4a",
        "progress_hooks": [progress_hook],
        "quiet": True,
        "no_warnings": True,
        # ── Fix partial downloads on long livestream VODs ──
        "retries": 15,
        "fragment_retries": 15,
        "skip_unavailable_fragments": False,
        "hls_use_mpegts": True,
        "concurrent_fragment_downloads": 4,
    }

    if not is_audio_only:
        opts["postprocessors"] = [{"key": "FFmpegVideoConvertor", "preferedformat": "mp4"}]

    # ── Clip / time range ──
    if clip_start or clip_end:
        start_s = parse_time(clip_start) if clip_start else 0
        end_s   = parse_time(clip_end)   if clip_end   else float("inf")
        opts["download_ranges"] = download_range_func(None, [(start_s, end_s)])
        opts["force_keyframes_at_cuts"] = True

    return opts


# ─── Search ───────────────────────────────────────────────────────────────────

def search_youtube(query: str, max_results: int = 10) -> list[dict]:
    print(f"\n  Searching for: \"{query}\"...")
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": True,
        "default_search": f"ytsearch{max_results}",
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        result = ydl.extract_info(query, download=False)

    videos = []
    for entry in result.get("entries", []):
        if entry:
            videos.append({
                "title": entry.get("title", "Unknown"),
                "url": f"https://www.youtube.com/watch?v={entry.get('id', '')}",
                "duration": entry.get("duration"),
                "channel": entry.get("uploader") or entry.get("channel", "Unknown"),
                "view_count": entry.get("view_count"),
            })
    return videos


def display_results(videos: list[dict]):
    print()
    for i, v in enumerate(videos, 1):
        dur = duration_str(v["duration"]) if v.get("duration") else "??:??"
        views = f"{v['view_count']:,}" if v.get("view_count") else "?"
        print(f"  [{i:2d}] {v['title'][:65]}")
        print(f"       {v['channel'][:40]}  |  {dur}  |  {views} views")
        print()


# ─── Download ─────────────────────────────────────────────────────────────────

def download_video(url: str, output_dir: Path = None, quality: str = None,
                   clip_start: str = None, clip_end: str = None):
    if output_dir is None:
        output_dir = DOWNLOAD_DIR
    if quality is None:
        quality = QUALITY

    print(f"\n  Fetching video info...")
    info_opts = {"quiet": True, "no_warnings": True}
    with yt_dlp.YoutubeDL(info_opts) as ydl:
        info = ydl.extract_info(url, download=False)

    title    = info.get("title", "Unknown")
    channel  = info.get("channel") or info.get("uploader", "Unknown")
    duration = info.get("duration")
    formats  = info.get("formats", [])
    heights  = [f.get("height") for f in formats if f.get("height")]
    max_res  = f"{max(heights)}p" if heights else "unknown"

    print(f"\n  Title      : {title}")
    print(f"  Channel    : {channel}")
    print(f"  Duration   : {duration_str(duration) if duration else '?'}")
    print(f"  Best res   : {max_res}")
    print(f"  Quality    : {QUALITY_LABELS.get(quality, quality)}")
    if clip_start or clip_end:
        print(f"  Clip       : {clip_start or '0:00'} → {clip_end or 'end'}")
    print(f"  Output     : {output_dir}/")

    confirm = input("\n  Download this video? [Y/n]: ").strip().lower()
    if confirm in ("n", "no"):
        print("  Cancelled.")
        return

    print()
    ydl_opts = get_ydl_opts(output_dir, quality, clip_start, clip_end)
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

    print(f"\n  Saved to: {output_dir}/\n")


# ─── Menus ────────────────────────────────────────────────────────────────────

def pick_quality() -> str:
    print("\n  Quality options:")
    keys = list(FORMAT_MAP.keys())
    for i, k in enumerate(keys, 1):
        marker = " *" if k == QUALITY else ""
        print(f"    [{i}] {QUALITY_LABELS[k]}{marker}")
    choice = input("  Choose quality (Enter to keep current): ").strip()
    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(keys):
            return keys[idx]
    return QUALITY


def menu_search():
    query = input("\n  Enter search keywords: ").strip()
    if not query:
        print("  No query entered.")
        return

    videos = search_youtube(query)
    if not videos:
        print("  No results found.")
        return

    display_results(videos)

    choice = input("  Enter number to download (or 0 to cancel): ").strip()
    if not choice.isdigit():
        print("  Invalid input.")
        return

    idx = int(choice)
    if idx == 0:
        return
    if idx < 1 or idx > len(videos):
        print("  Out of range.")
        return

    download_video(videos[idx - 1]["url"])


def ask_clip_range() -> tuple[str | None, str | None]:
    """Ask user for an optional clip range. Returns (start, end) or (None, None)."""
    want_clip = input("  Download a clip? [y/N]: ").strip().lower()
    if want_clip not in ("y", "yes"):
        return None, None
    print("  Enter times as HH:MM:SS or MM:SS (leave blank for start/end of video)")
    start = input("  Clip start: ").strip() or None
    end   = input("  Clip end  : ").strip() or None
    return start, end


def menu_url():
    url = input("\n  Paste YouTube URL: ").strip()
    if not url:
        print("  No URL entered.")
        return
    if "youtube.com" not in url and "youtu.be" not in url:
        print("  Doesn't look like a YouTube URL.")
        return
    clip_start, clip_end = ask_clip_range()
    download_video(url, clip_start=clip_start, clip_end=clip_end)


def menu_batch():
    print("\n  Paste YouTube URLs (one per line). Empty line to start downloading.")
    urls = []
    while True:
        line = input("  URL: ").strip()
        if not line:
            break
        if "youtube.com" in line or "youtu.be" in line:
            urls.append(line)
        else:
            print("  Skipped (not a YouTube URL).")

    if not urls:
        print("  No valid URLs entered.")
        return

    print(f"\n  {len(urls)} video(s) queued.")
    for i, url in enumerate(urls, 1):
        print(f"\n  ── Video {i}/{len(urls)} ──")
        download_video(url)


def main():
    global QUALITY, DOWNLOAD_DIR

    print("╔════════════════════════════════════════╗")
    print("║     YouTube Downloader — Best Quality  ║")
    print("╚════════════════════════════════════════╝")
    print(f"  Output folder : {DOWNLOAD_DIR}")
    print(f"  Quality       : {QUALITY_LABELS[QUALITY]}\n")

    while True:
        print("  [1] Search YouTube")
        print("  [2] Download by URL")
        print("  [3] Batch download (multiple URLs)")
        print("  [4] Change quality")
        print("  [5] Change output folder")
        print("  [0] Exit\n")

        choice = input("  Choose an option: ").strip()

        if choice == "1":
            menu_search()
        elif choice == "2":
            menu_url()
        elif choice == "3":
            menu_batch()
        elif choice == "4":
            QUALITY = pick_quality()
            print(f"  Quality set to: {QUALITY_LABELS[QUALITY]}")
        elif choice == "5":
            new_dir = input("  Enter new output path: ").strip()
            if new_dir:
                DOWNLOAD_DIR = Path(new_dir).expanduser().resolve()
                DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
                print(f"  Output folder set to: {DOWNLOAD_DIR}")
        elif choice == "0":
            print("\n  Goodbye.\n")
            sys.exit(0)
        else:
            print("  Invalid option.\n")


if __name__ == "__main__":
    main()
