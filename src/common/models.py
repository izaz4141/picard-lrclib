from __future__ import annotations
from enum import Enum
from typing import TypedDict

class LrclibTrack(TypedDict, total=False):
    """A single track object returned by the LRCLIB API."""

    id: int
    trackName: str
    artistName: str
    albumName: str
    duration: int
    instrumental: bool
    plainLyrics: str | None
    syncedLyrics: str | None
    lyricsfile: str | None

class LyricsType(Enum):
    PLAIN = 1
    SYNCED = 2
    LYRICSFILE = 3
    NONE = 4

"""Preference for a given lyrics type. Higher is better (more priority). -1 (or any negative number) means disabled"""
LyricsTypePref = tuple[LyricsType, int]

default_lyrics_preference: list[LyricsTypePref] = [(LyricsType.SYNCED, 1), (LyricsType.PLAIN, 0), (LyricsType.LYRICSFILE, -1)]