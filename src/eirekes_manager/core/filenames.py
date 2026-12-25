# src/eirekes_manager/core/filenames.py
"""File names for renamed tracks: "03 - Artist - Title.mp3" or "03 - Title.mp3"."""

import os
import re

AUDIO_EXTENSIONS = ('.mp3', '.m4a', '.flac', '.wav')

# File name formats
FORMAT_ARTIST_TITLE = "number_artist_title"   # 03 - Artist - Title.mp3 (default)
FORMAT_TITLE = "number_title"                 # 03 - Title.mp3


def sanitize_filename(name):
    """Remove characters that are not allowed in file names."""
    return re.sub(r'[<>:"/\\|?*]', '', name or "").strip()


def track_filename(tracknumber, artist, title, ext, name_format=FORMAT_ARTIST_TITLE):
    """File name in the chosen format (track "00" / "Unknown" when missing)."""
    try:
        t_str = f"{int(tracknumber):02d}"
    except (ValueError, TypeError):
        t_str = "00"
    clean_title = sanitize_filename(title) or "Unknown"
    if name_format == FORMAT_TITLE:
        return f"{t_str} - {clean_title}{ext}"
    clean_artist = sanitize_filename(artist) or "Unknown"
    return f"{t_str} - {clean_artist} - {clean_title}{ext}"


def natural_key(name):
    """Sort key that compares numbers by value: "2. x" < "10. x"."""
    # split on digits: text and numbers always alternate, so they never get compared
    parts = re.split(r'([0-9]+)', name.casefold())
    return [int(p) if i % 2 else p for i, p in enumerate(parts)], name


def list_audio_files(folder):
    """Audio file names in `folder`, in natural order ([] when it can't be read)."""
    try:
        return sorted((f for f in os.listdir(folder) if f.lower().endswith(AUDIO_EXTENSIONS)),
                      key=natural_key)
    except OSError:
        return []
