# src/eirekes_manager/scraping/album_scraper.py
"""
Album page of oilsjterseliekes.be -> album info + track list.

The parsing functions work on HTML text (no network), AlbumScraper does the
downloading. A track is returned as [Num, Title, Artist, Lyrics, Comment].

Page layout (since the redesign of 2026):
  h1, .cd-hero__meta            album title; group, year, volume, track count
  ol.tracklist > li             one track, with .tracklist__nr / __title / __sub
  .tracklist__meta > span       "Schrijver ..." / "Origineel ..." (.tracklist__lbl)
"""

import logging
import re

import requests
from bs4 import BeautifulSoup

from .lyrics_scraper import TRACK_ROWS, LyricsScraper, normalize_title

ORIGINAL_LABEL = "origineel"

# Typographic characters -> plain ones, for tags and file names
CHAR_MAP = str.maketrans({
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2013": "-",
    "\u2026": "...",
})


def clean_text(element):
    """Text of an element on one line, with plain quotes ("" for None)."""
    if element is None:
        return ""
    return " ".join(element.get_text().translate(CHAR_MAP).split())


def parse_album_info(soup):
    """[title, group, year, volume, track count]; [] when there is no title."""
    title = clean_text(soup.select_one("main h1"))
    if not title:
        return []
    group = year = volume = count = ""
    for element in soup.select(".cd-hero__meta > *"):
        text = clean_text(element)
        if re.fullmatch(r"\d{4}", text):
            year = text
        elif re.fullmatch(r"Volume \S+", text):
            volume = text
        elif re.fullmatch(r"\d+ nummers?", text):
            count = text
        elif not group:
            group = text
    return [title, group, year, volume, count]


def parse_original(row):
    """The "Origineel" text of a track row ("" when not given)."""
    for item in row.select(".tracklist__meta > span"):
        label = clean_text(item.select_one(".tracklist__lbl"))
        if label.lower().rstrip(" :") == ORIGINAL_LABEL:
            return clean_text(item)[len(label):].strip()
    return ""


def parse_album_html(html_content):
    """(album info, tracks) from an album page; the lyrics are still empty."""
    soup = BeautifulSoup(html_content, "html.parser")
    tracks = []
    for row in soup.select(TRACK_ROWS):
        title = clean_text(row.select_one(".tracklist__title"))
        if not title:
            continue
        tracks.append([
            clean_text(row.select_one(".tracklist__nr")),
            title,
            clean_text(row.select_one(".tracklist__sub")),
            "",
            parse_original(row),
        ])
    album = parse_album_info(soup)
    if not album or not tracks:
        logging.warning("No album or tracks found: has the website layout changed?")
        return [], []
    return album, tracks


class AlbumScraper:
    def __init__(self):
        self.lyrics_scraper = LyricsScraper()

    def fetch_data(self, album_url):
        """(album info, tracks) for an album URL; ([], []) when it fails."""
        album_data, tracks = self.fetch_album_metadata(album_url)
        if not tracks:
            return album_data, tracks

        try:
            lyrics_map = self.lyrics_scraper.get_lyrics_map_from_album(album_url)
        except Exception as e:
            logging.warning(f"Error fetching lyrics map: {e}")
            lyrics_map = {}

        for track in tracks:
            track[3] = lyrics_map.get(normalize_title(track[1]), "")
        return album_data, tracks

    def fetch_album_metadata(self, url):
        try:
            response = requests.get(url, timeout=15)
            response.raise_for_status()
        except Exception as e:
            logging.warning(f"Scrape Error: {e}")
            return [], []
        return parse_album_html(response.text)
