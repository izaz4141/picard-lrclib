from __future__ import annotations

from typing import NamedTuple

from picard.plugin3.api import PluginApi


class Option(NamedTuple):
    """A plugin option: config key, UI label, and default value."""

    key: str
    desc: str
    default: bool | int


# All plugin options in display order.
OPTIONS: tuple[Option, ...] = (
    Option("plain_lyrics_priority", "Plain lyrics priority", 0),
    Option("synced_lyrics_priority", "Synchronized lyrics priority", 1),
    Option("lyricsfile_priority", "Lyricsfile priority", -1),
    Option("get_on_load", "Search for lyrics when loading tracks", False),
    Option("get_on_save", "Search for lyrics when saving files", False),
    Option("auto_overwrite", "Auto overwrite existing lyrics", False),
    Option("save_lrc_file", "Save .lrc file alongside audio files", False),
    Option("ignore_instrumental", "Ignore instrumental lyrics", False),
    Option("plain_as_txt", "Save plain lyrics as .txt", False),
    Option("lyricsfile_as_yml", "Save Lyricsfile as .yml", False),
)


def register_options(api: PluginApi) -> None:
    """Register all plugin options with their default values."""
    for option in OPTIONS:
        api.plugin_config.register_option(option.key, option.default)