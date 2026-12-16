from __future__ import annotations

import pytest

from src.common.util import (
    format_duration,
    parse_duration,
    pick_lyrics,
    truncate_text,
)

from src.common.models import LyricsType, LyricsTypePref

LYRICSFILE_SAMPLE = """version: '1.0'

metadata:
  title: 'Morning Light'
  artist: 'Example Artist'

plain: |
  Morning light through the window
  A new day begins
"""


def test_format_duration_minutes() -> None:
    assert format_duration(0) == "0:00"
    assert format_duration(59) == "0:59"
    assert format_duration(60) == "1:00"
    assert format_duration(3599) == "59:59"


def test_format_duration_hours() -> None:
    assert format_duration(3600) == "1:00:00"
    assert format_duration(3661) == "1:01:01"
    assert format_duration(86399) == "23:59:59"


def test_parse_duration_minutes() -> None:
    assert parse_duration("1:00") == 60
    assert parse_duration("0:59") == 59
    assert parse_duration("2:30 ") == 150


def test_parse_duration_hours() -> None:
    assert parse_duration("1:01:01") == 3661


def test_parse_duration_zero_padded() -> None:
    assert parse_duration("02:30") == 150
    assert parse_duration("01:02:30") == 3750
    assert parse_duration("00:00:00") == 0


@pytest.mark.parametrize("seconds", [0, 5, 60, 3599, 3600, 3661])
def test_parse_duration_roundtrip(seconds: int) -> None:
    assert parse_duration(format_duration(seconds)) == seconds


@pytest.mark.parametrize("value", ["", "abc", "1:x", "1:2:3:4"])
def test_parse_duration_invalid(value: str) -> None:
    with pytest.raises(ValueError):
        parse_duration(value)


def test_truncate_text_short_unchanged() -> None:
    assert truncate_text("hello\nworld") == "hello\nworld"


def test_truncate_text_long_line() -> None:
    result = truncate_text("x" * 100, max_lines=5, max_chars_per_line=10)
    assert len(result.splitlines()) == 1
    assert result.endswith("…")


def test_truncate_text_max_lines() -> None:
    text = "\n".join(str(i) for i in range(10))
    result = truncate_text(text, max_lines=3)
    lines = result.splitlines()
    assert len(lines) == 3
    assert lines[-1].endswith("…")


def test_pick_lyrics_prefers_synced() -> None:
    track = {"plainLyrics": "plain", "syncedLyrics": "[00:01.00] synced"}
    lyrics_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 0), (LyricsType.LYRICSFILE, -1), (LyricsType.SYNCED, 1)]
    assert pick_lyrics(track, lyrics_preference) == ("[00:01.00] synced", LyricsType.SYNCED)


def test_pick_lyrics_prefers_plain() -> None:
    track = {"plainLyrics": "plain", "syncedLyrics": "[00:01.00] synced"}
    lyrics_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 1), (LyricsType.LYRICSFILE, -1), (LyricsType.SYNCED, 0)]
    assert pick_lyrics(track, lyrics_preference) == ("plain", LyricsType.PLAIN)


def test_pick_lyrics_falls_back_to_plain() -> None:
    track = {"plainLyrics": "plain"}
    lyrics_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 0), (LyricsType.LYRICSFILE, -1), (LyricsType.SYNCED, 1)]
    assert pick_lyrics(track, lyrics_preference) == ("plain", LyricsType.PLAIN)


def test_pick_lyrics_falls_back_to_synced() -> None:
    track = {"syncedLyrics": "[00:01.00] synced"}
    lyrics_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 1), (LyricsType.LYRICSFILE, -1), (LyricsType.SYNCED, 0)]
    assert pick_lyrics(track, lyrics_preference) == (
        "[00:01.00] synced",
        LyricsType.SYNCED,
    )


def test_pick_lyrics_missing() -> None:
    synced_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 0), (LyricsType.LYRICSFILE, -1), (LyricsType.SYNCED, 1)]
    plain_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 1), (LyricsType.LYRICSFILE, -1), (LyricsType.SYNCED, 0)]
    assert pick_lyrics({}, synced_preference) == (None, LyricsType.NONE)
    assert pick_lyrics({}, plain_preference) == (None, LyricsType.NONE)


def test_pick_lyrics_ignores_empty_strings() -> None:
    track = {"plainLyrics": "", "syncedLyrics": ""}
    synced_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 0), (LyricsType.LYRICSFILE, -1), (LyricsType.SYNCED, 1)]
    plain_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 1), (LyricsType.LYRICSFILE, -1), (LyricsType.SYNCED, 0)]
    assert pick_lyrics(track, synced_preference) == (None, LyricsType.NONE)
    assert pick_lyrics(track, plain_preference) == (None, LyricsType.NONE)


def test_pick_lyrics_ignores_whitespace() -> None:
    track = {"plainLyrics": "   ", "syncedLyrics": "\n\t"}
    synced_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 0), (LyricsType.LYRICSFILE, -1), (LyricsType.SYNCED, 1)]
    plain_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 1), (LyricsType.LYRICSFILE, -1), (LyricsType.SYNCED, 0)]
    assert pick_lyrics(track, synced_preference) == (None, LyricsType.NONE)
    assert pick_lyrics(track, plain_preference) == (None, LyricsType.NONE)

def test_pick_lyrics_prefers_lyricsfile() -> None:
    track = {
        "plainLyrics": "plain",
        "syncedLyrics": "[00:01.00] synced",
        "lyricsfile": LYRICSFILE_SAMPLE,
    }
    lyrics_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 0), (LyricsType.LYRICSFILE, 2), (LyricsType.SYNCED, 1)]
    assert pick_lyrics(track, lyrics_preference) == (LYRICSFILE_SAMPLE, LyricsType.LYRICSFILE)


def test_pick_lyrics_prefers_lyricsfile_over_plain_only() -> None:
    track = {"plainLyrics": "plain", "lyricsfile": LYRICSFILE_SAMPLE}
    lyrics_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 1), (LyricsType.LYRICSFILE, 2), (LyricsType.SYNCED, 0)]
    assert pick_lyrics(track, lyrics_preference) == (LYRICSFILE_SAMPLE, LyricsType.LYRICSFILE)


def test_pick_lyrics_prefers_lyricsfile_over_synced_only() -> None:
    track = {"syncedLyrics": "[00:01.00] synced", "lyricsfile": LYRICSFILE_SAMPLE}
    lyrics_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 0), (LyricsType.LYRICSFILE, 2), (LyricsType.SYNCED, 1)]
    assert pick_lyrics(track, lyrics_preference) == (LYRICSFILE_SAMPLE, LyricsType.LYRICSFILE)


def test_pick_lyrics_lyricsfile_only() -> None:
    track = {"lyricsfile": LYRICSFILE_SAMPLE}
    lyrics_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 0), (LyricsType.LYRICSFILE, 2), (LyricsType.SYNCED, 1)]
    assert pick_lyrics(track, lyrics_preference) == (LYRICSFILE_SAMPLE, LyricsType.LYRICSFILE)


def test_pick_lyrics_lyricsfile_falls_back_to_synced() -> None:
    track = {"plainLyrics": "plain", "syncedLyrics": "[00:01.00] synced"}
    lyrics_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 0), (LyricsType.LYRICSFILE, 2), (LyricsType.SYNCED, 1)]
    assert pick_lyrics(track, lyrics_preference) == ("[00:01.00] synced", LyricsType.SYNCED)


def test_pick_lyrics_lyricsfile_falls_back_to_plain() -> None:
    track = {"plainLyrics": "plain", "syncedLyrics": "[00:01.00] synced"}
    lyrics_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 1), (LyricsType.LYRICSFILE, 2), (LyricsType.SYNCED, 0)]
    assert pick_lyrics(track, lyrics_preference) == ("plain", LyricsType.PLAIN)


def test_pick_lyrics_lyricsfile_empty_falls_back() -> None:
    track = {"plainLyrics": "plain", "syncedLyrics": "[00:01.00] synced", "lyricsfile": ""}
    lyrics_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 0), (LyricsType.LYRICSFILE, 2), (LyricsType.SYNCED, 1)]
    assert pick_lyrics(track, lyrics_preference) == ("[00:01.00] synced", LyricsType.SYNCED)


def test_pick_lyrics_lyricsfile_whitespace_falls_back() -> None:
    track = {"plainLyrics": "plain", "lyricsfile": "  \n\t"}
    lyrics_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 0), (LyricsType.LYRICSFILE, 2), (LyricsType.SYNCED, 1)]
    assert pick_lyrics(track, lyrics_preference) == ("plain", LyricsType.PLAIN)


def test_pick_lyrics_lyricsfile_missing() -> None:
    lyrics_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 0), (LyricsType.LYRICSFILE, 2), (LyricsType.SYNCED, 1)]
    assert pick_lyrics({}, lyrics_preference) == (None, LyricsType.NONE)


def test_pick_lyrics_lyricsfile_ignores_all_empty() -> None:
    track = {"plainLyrics": "", "syncedLyrics": "", "lyricsfile": ""}
    lyrics_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 0), (LyricsType.LYRICSFILE, 2), (LyricsType.SYNCED, 1)]
    assert pick_lyrics(track, lyrics_preference) == (None, LyricsType.NONE)


def test_pick_lyrics_lyricsfile_ignores_all_whitespace() -> None:
    track = {"plainLyrics": "   ", "syncedLyrics": "\n\t", "lyricsfile": " \n "}
    lyrics_preference: list[LyricsTypePref] = [(LyricsType.PLAIN, 0), (LyricsType.LYRICSFILE, 2), (LyricsType.SYNCED, 1)]
    assert pick_lyrics(track, lyrics_preference) == (None, LyricsType.NONE)


def test_pick_lyrics_lyricsfile_preferred_regardless_of_order_in_list() -> None:
    track = {
        "plainLyrics": "plain",
        "syncedLyrics": "[00:01.00] synced",
        "lyricsfile": LYRICSFILE_SAMPLE,
    }
    lyrics_preference: list[LyricsTypePref] = [(LyricsType.SYNCED, 1), (LyricsType.PLAIN, 0), (LyricsType.LYRICSFILE, 2)]
    assert pick_lyrics(track, lyrics_preference) == (LYRICSFILE_SAMPLE, LyricsType.LYRICSFILE)

def test_pick_lyrics_lyricsfile_preferred_no_other_lyrics() -> None:
    track = {
        "lyricsfile": LYRICSFILE_SAMPLE,
    }
    lyrics_preference: list[LyricsTypePref] = [(LyricsType.SYNCED, 1), (LyricsType.PLAIN, 0), (LyricsType.LYRICSFILE, -1)]
    assert pick_lyrics(track, lyrics_preference) == (None, LyricsType.NONE)