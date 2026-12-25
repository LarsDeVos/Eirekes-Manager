"""Scraper parsing on saved HTML snippets (no network)."""

from eirekes_manager.scraping import album_scraper
from eirekes_manager.scraping.album_scraper import AlbumScraper, parse_album_html
from eirekes_manager.scraping.lyrics_scraper import (
    normalize_title, parse_lyrics, parse_track_links)

ALBUM_HTML = """
<main>
<h1>X (As De Mèrt Omploft!) &#8211; \u2019t Es</h1>
<div class="cd-hero__meta"><span>De Zjieverleppen</span>
  <a href="/jaar/2026/">2026</a> <span>Volume 10</span> <span>3 nummers</span></div>
<ol class="tracklist">
<li class="tracklist__row"><a href="https://oilsjterseliekes.be/tracks/usb/">
  <span class="tracklist__nr">1</span>
  <span><span class="tracklist__title">E Nekkeg USB\u2019ken</span>
    <span class="tracklist__sub">De Zjiëverleppen &amp; Co</span>
    <span class="tracklist__meta">
      <span><span class="tracklist__lbl">Schrijver</span> Chris Boone</span>
      <span><span class="tracklist__lbl">Origineel</span> Vlieg Uit (Hansi &amp; Gasd\u2019rop)</span>
    </span></span>
  <span class="badges"><span class="badge">Video</span></span></a></li>
<li class="tracklist__row"><a href="https://oilsjterseliekes.be/tracks/mert-2/">
  <span class="tracklist__nr">2</span>
  <span><span class="tracklist__title">As De Mèrt Omploft</span>
    <span class="tracklist__sub">Prinsj 2027 Timo</span>
    <span class="tracklist__meta">
      <span><span class="tracklist__lbl">Schrijver</span> Chris Boone</span></span></span></a></li>
<li class="tracklist__row"><a href="https://oilsjterseliekes.be/tracks/1985/">
  <span class="tracklist__nr">3</span>
  <span><span class="tracklist__title">1985</span></span></a></li>
</ol>
<aside><h3><a href="https://oilsjterseliekes.be/tracks/mert/">As De Mèrt Omploft</a></h3></aside>
</main>
"""


def test_parse_album_html():
    album, tracks = parse_album_html(ALBUM_HTML)
    assert album == ["X (As De Mèrt Omploft!) - 't Es", "De Zjieverleppen", "2026",
                     "Volume 10", "3 nummers"]
    assert tracks == [
        ["1", "E Nekkeg USB'ken", "De Zjiëverleppen & Co", "", "Vlieg Uit (Hansi & Gasd'rop)"],
        ["2", "As De Mèrt Omploft", "Prinsj 2027 Timo", "", ""],
        ["3", "1985", "", "", ""],
    ]


def test_parse_album_html_without_year():
    html = ALBUM_HTML.replace('<a href="/jaar/2026/">2026</a>', "")
    assert parse_album_html(html)[0][2] == ""


def test_parse_album_html_unknown_page():
    assert parse_album_html("<main><h1>Iets anders</h1></main>") == ([], [])
    assert parse_album_html("<table><tr><td>oud</td></tr></table>") == ([], [])


def test_fetch_data_combines_tracks_and_lyrics(monkeypatch):
    class Resp:
        text = ALBUM_HTML

        def raise_for_status(self):
            pass

    monkeypatch.setattr(album_scraper.requests, "get", lambda url, timeout=None: Resp())
    scraper = AlbumScraper()
    monkeypatch.setattr(scraper.lyrics_scraper, "get_lyrics_map_from_album",
                        lambda url: {"as de mert omploft": "tekst"})
    album, tracks = scraper.fetch_data("https://oilsjterseliekes.be/cds/x/")
    assert album[2] == "2026"
    assert tracks[1] == ["2", "As De Mèrt Omploft", "Prinsj 2027 Timo", "tekst", ""]
    assert tracks[0][3] == ""


def test_fetch_data_network_error_returns_empty(monkeypatch):
    def boom(url, timeout=None):
        raise OSError("offline")
    monkeypatch.setattr(album_scraper.requests, "get", boom)
    assert AlbumScraper().fetch_data("https://x") == ([], [])


# ---------- lyrics ----------
def test_parse_track_links_skips_links_outside_track_list():
    assert parse_track_links(ALBUM_HTML) == [
        "https://oilsjterseliekes.be/tracks/usb/",
        "https://oilsjterseliekes.be/tracks/mert-2/",
        "https://oilsjterseliekes.be/tracks/1985/",
    ]


def test_normalize_title():
    assert normalize_title("Ik Leef V&#233;r Carnaval!") == "ik leef ver carnaval"
    assert normalize_title("’t Es  Noig") == "t es noig"


def test_parse_track_links():
    html = """<main><ol class="tracklist"><li><a href="https://oilsjterseliekes.be/tracks/a/">a</a>
              <a href="/tracks/b/">b</a><a href="nl/tracks/c/">c</a>
              <a href="/tracks/b/">dup</a><a href="https://elders.be/tracks/x">x</a>
              <a href="/cds/y/">y</a></li></ol></main>"""
    assert parse_track_links(html) == [
        "https://oilsjterseliekes.be/tracks/a/",
        "https://oilsjterseliekes.be/tracks/b/",
        "https://oilsjterseliekes.be/nl/tracks/c/",
    ]


def test_parse_lyrics():
    page = "<h1>Titel</h1><div class='lyrics' id='songtekst'>" + "<p>regel</p>" * 5 + "</div>"
    lyrics, soup = parse_lyrics(page)
    assert lyrics == "\n".join(["regel"] * 5)
    assert soup.find("h1").get_text() == "Titel"


def test_parse_lyrics_too_short_or_missing():
    assert parse_lyrics("<div class='lyrics'><p>kort</p></div>")[0] is None
    empty = "<div class='lyrics-empty empty'>" + "<p>ontbreekt</p>" * 6 + "</div>"
    assert parse_lyrics(empty)[0] is None
