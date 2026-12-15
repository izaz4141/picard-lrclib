from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from src.common.files import (
    find_orphaned_sidecars,
    has_matching_audio,
    lrc_base_path,
    lyrics_lrc_path,
    read_lyrics_file,
    remove_lrc_files,
    remove_sidecars,
    scan_orphaned_sidecars,
    write_lyrics_file,
)

from src.common.models import LyricsType


# ---------------------------------------------------------------------------
# lrc_base_path
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "filename,expected",
    [
        # POSIX
        ("/music/artist/song.mp3", "/music/artist/song"),
        ("/m/song.flac", "/m/song"),
        ("/a/b/with.dots.name.ogg", "/a/b/with.dots.name"),
        # Relative
        ("song.mp3", "song"),
        ("a/b/song.mp3", "a/b/song"),
        # Windows drive paths
        (r"C:\Music\song.mp3", r"C:\Music\song"),
        (r"C:\Music\a.b\song.flac", r"C:\Music\a.b\song"),
        (r"D:\song.mp3", r"D:\song"),
        # Windows drive with forward slashes (mixed)
        ("C:/Music/song.mp3", "C:/Music/song"),
        # UNC network paths (backslash)
        (r"\\server\share\song.mp3", r"\\server\share\song"),
        (r"\\server\share\a.b\song.flac", r"\\server\share\a.b\song"),
        # UNC network paths (forward slash)
        ("//server/share/song.mp3", "//server/share/song"),
        ("//server/share/a.b/song.flac", "//server/share/a.b/song"),
        # Extension edge cases
        ("/m/song", "/m/song"),          # no extension
        ("/m/song.", "/m/song"),         # trailing dot
        ("/m/.hidden", "/m/.hidden"),    # dotfile: splitext treats as no ext
        ("/m/song.tar.gz", "/m/song.tar"),  # only last ext stripped
    ],
)
def test_lrc_base_path(filename: str, expected: str) -> None:
    assert lrc_base_path(filename) == expected


def test_lrc_base_path_preserves_separators() -> None:
    """The base path must preserve the original separator style so that
    downstream open() calls see the same representation."""
    # Windows backslash path must not become forward-slash
    assert "\\" in lrc_base_path(r"C:\Music\song.mp3")
    # POSIX forward-slash path must not become backslash
    assert "/" in lrc_base_path("/music/song.mp3")
    # UNC backslash path must keep its double-backslash prefix
    assert lrc_base_path(r"\\server\share\song.mp3").startswith("\\\\")
    # UNC forward-slash path must keep its double-forward-slash prefix
    assert lrc_base_path("//server/share/song.mp3").startswith("//")


# ---------------------------------------------------------------------------
# lyrics_lrc_path
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "filename,lyrics_type,plain_as_txt,lyricsfile_as_yml,expected",
    [
        # POSIX
        ("/m/song.mp3", LyricsType.SYNCED, False, False, "/m/song.lrc"),
        ("/m/song.mp3", LyricsType.SYNCED, False, True, "/m/song.lrc"),
        ("/m/song.mp3", LyricsType.PLAIN, False, False, "/m/song.lrc"),
        ("/m/song.mp3", LyricsType.PLAIN, False, True, "/m/song.lrc"),
        ("/m/song.mp3", LyricsType.LYRICSFILE, False, False, "/m/song.lrc"),
        ("/m/song.mp3", LyricsType.LYRICSFILE, False, True, "/m/song.yml"),

        ("/m/song.mp3", LyricsType.PLAIN, True, False, "/m/song.txt"),
        ("/m/song.mp3", LyricsType.PLAIN, True, True, "/m/song.txt"),
        ("/m/song.mp3", LyricsType.SYNCED, True, False, "/m/song.lrc"),
        ("/m/song.mp3", LyricsType.SYNCED, True, True, "/m/song.lrc"),
        ("/m/song.mp3", LyricsType.LYRICSFILE, True, False, "/m/song.lrc"),
        ("/m/song.mp3", LyricsType.LYRICSFILE, True, True, "/m/song.yml"),
        # Windows drive
        (r"C:\M\song.mp3", LyricsType.SYNCED, False, False, r"C:\M\song.lrc"),
        (r"C:\M\song.mp3", LyricsType.PLAIN, True, False, r"C:\M\song.txt"),
        (r"C:\M\song.mp3", LyricsType.LYRICSFILE, False, True, r"C:\M\song.yml"),
        # UNC backslash
        (r"\\server\share\song.mp3", LyricsType.SYNCED, False, False, r"\\server\share\song.lrc"),
        (r"\\server\share\song.mp3", LyricsType.PLAIN, True, False, r"\\server\share\song.txt"),
        (r"\\server\share\song.mp3", LyricsType.LYRICSFILE, True, True, r"\\server\share\song.yml"),
        # UNC forward-slash
        ("//server/share/song.mp3", LyricsType.SYNCED, False, False, "//server/share/song.lrc"),
        ("//server/share/song.mp3", LyricsType.PLAIN, True, False, "//server/share/song.txt"),
        ("//server/share/song.mp3", LyricsType.LYRICSFILE, True, True, "//server/share/song.yml"),
    ],
)
def test_lyrics_lrc_path(
    filename: str, lyrics_type: LyricsType, plain_as_txt: bool, lyricsfile_as_yml: bool, expected: str
) -> None:
    assert lyrics_lrc_path(filename, lyrics_type, plain_as_txt, lyricsfile_as_yml) == expected


def test_lyrics_lrc_path_preserves_separators() -> None:
    """lyrics_lrc_path must not inject '/' into a Windows or UNC path."""
    win = lyrics_lrc_path(r"C:\M\song.mp3", LyricsType.SYNCED, False, False)
    assert "\\" in win and "/" not in win

    unc = lyrics_lrc_path(r"\\server\share\song.mp3", LyricsType.SYNCED, False, False)
    assert unc.startswith("\\\\") and "/" not in unc

    posix = lyrics_lrc_path("/m/song.mp3", LyricsType.SYNCED, False, False)
    assert "/" in posix


# ---------------------------------------------------------------------------
# read/write roundtrip
# ---------------------------------------------------------------------------

def test_read_write_roundtrip(tmp_path: Path, make_api: Callable[..., Any]) -> None:
    api = make_api()
    target = tmp_path / "song.lrc"
    assert write_lyrics_file(api, str(target), "héllo\nworld") is None
    assert read_lyrics_file(str(target)) == "héllo\nworld"


def test_read_write_roundtrip_unicode_filename(
    tmp_path: Path, make_api: Callable[..., Any]
) -> None:
    api = make_api()
    target = tmp_path / "日本語-ñ.lrc"
    assert write_lyrics_file(api, str(target), "hello") is None
    assert read_lyrics_file(str(target)) == "hello"


# ---------------------------------------------------------------------------
# write_lyrics_file
# ---------------------------------------------------------------------------

def test_write_lyrics_file_preserves_permissions(
    tmp_path: Path, make_api: Callable[..., Any]
) -> None:
    api = make_api()
    target = tmp_path / "song.lrc"
    target.write_text("old", encoding="utf-8")
    os.chmod(target, 0o640)

    assert write_lyrics_file(api, str(target), "new") is None

    assert target.stat().st_mode & 0o777 == 0o640


def test_write_lyrics_file_error(tmp_path: Path, make_api: Callable[..., Any]) -> None:
    api = make_api()
    bad_path = tmp_path / "missing" / "song.lrc"
    error = write_lyrics_file(api, str(bad_path), "x")
    assert error is not None
    assert api.logger.errors


def test_write_lyrics_file_preserves_old_on_failure(
    tmp_path: Path, make_api: Callable[..., Any], monkeypatch: Any
) -> None:
    api = make_api()
    target = tmp_path / "song.lrc"
    target.write_text("old", encoding="utf-8")

    def fail_replace(*args: Any, **kwargs: Any) -> None:
        raise OSError("boom")

    monkeypatch.setattr(os, "replace", fail_replace)

    error = write_lyrics_file(api, str(target), "new")

    assert error is not None
    assert target.read_text(encoding="utf-8") == "old"
    assert not list(tmp_path.glob(".lrc-*.tmp"))


@pytest.mark.skipif(os.name != "nt", reason="Windows-only path semantics")
def test_write_lyrics_file_windows_drive_path(
    tmp_path: Path, make_api: Callable[..., Any]
) -> None:
    """Ensure a Windows drive path (backslash) round-trips through write/read."""
    api = make_api()
    target = tmp_path / "song.lrc"
    native = str(target)  # already backslash on Windows

    assert write_lyrics_file(api, native, "windows") is None
    assert read_lyrics_file(native) == "windows"


@pytest.mark.skipif(os.name != "nt", reason="Windows-only path semantics")
def test_write_lyrics_file_accepts_forward_slash_windows(
    tmp_path: Path, make_api: Callable[..., Any]
) -> None:
    """Forward-slash variant of a Windows path should resolve to the same file."""
    api = make_api()
    target = tmp_path / "song.lrc"
    forward = str(target).replace("\\", "/")

    assert write_lyrics_file(api, forward, "forward") is None
    assert read_lyrics_file(str(target)) == "forward"


def test_write_lyrics_file_tolerates_chmod_failure(
    tmp_path: Path, make_api: Callable[..., Any], monkeypatch: Any
) -> None:
    """A share that rejects POSIX modes must not fail the whole write."""
    api = make_api()
    target = tmp_path / "song.lrc"

    def fail_chmod(*args: Any, **kwargs: Any) -> None:
        raise OSError("operation not permitted")

    monkeypatch.setattr(os, "chmod", fail_chmod)

    assert write_lyrics_file(api, str(target), "net") is None
    assert read_lyrics_file(str(target)) == "net"


def test_write_lyrics_file_tolerates_copymode_failure(
    tmp_path: Path, make_api: Callable[..., Any], monkeypatch: Any
) -> None:
    """A share that rejects mode copying must still replace the sidecar."""
    api = make_api()
    target = tmp_path / "song.lrc"
    target.write_text("old", encoding="utf-8")

    def fail_copymode(*args: Any, **kwargs: Any) -> None:
        raise OSError("operation not permitted")

    monkeypatch.setattr("shutil.copymode", fail_copymode)

    assert write_lyrics_file(api, str(target), "new") is None
    assert target.read_text(encoding="utf-8") == "new"


@pytest.mark.skipif(os.name == "nt", reason="POSIX filename byte semantics")
def test_read_write_roundtrip_non_utf8_filename(
    tmp_path: Path, make_api: Callable[..., Any]
) -> None:
    """Filenames that are not valid UTF-8 must round-trip (no Qt/QUrl layer)."""
    api = make_api()
    target = os.fsdecode(os.fsencode(str(tmp_path)) + b"/bad\xff.lrc")
    assert write_lyrics_file(api, target, "hello") is None
    assert read_lyrics_file(target) == "hello"


# ---------------------------------------------------------------------------
# remove_lrc_files
# ---------------------------------------------------------------------------

def test_remove_lrc_files(tmp_path: Path, make_api: Callable[..., Any]) -> None:
    api = make_api()
    (tmp_path / "song.mp3").write_text("", encoding="utf-8")
    base = tmp_path / "song"
    lrc = tmp_path / "song.lrc"
    txt = tmp_path / "song.txt"
    lrc.write_text("a", encoding="utf-8")
    txt.write_text("b", encoding="utf-8")

    remove_lrc_files(api, str(base))

    assert not lrc.exists()
    assert not txt.exists()


def test_remove_lrc_files_preserves_unproven_txt(
    tmp_path: Path, make_api: Callable[..., Any]
) -> None:
    api = make_api()
    base = tmp_path / "song"
    lrc = tmp_path / "song.lrc"
    txt = tmp_path / "song.txt"
    lrc.write_text("a", encoding="utf-8")
    txt.write_text("b", encoding="utf-8")

    remove_lrc_files(api, str(base))

    assert not lrc.exists()
    assert txt.exists()


def test_remove_lrc_files_skips_new_file(
    tmp_path: Path, make_api: Callable[..., Any]
) -> None:
    api = make_api()
    (tmp_path / "song.mp3").write_text("", encoding="utf-8")
    base = tmp_path / "song"
    lrc = tmp_path / "song.lrc"
    txt = tmp_path / "song.txt"
    lrc.write_text("a", encoding="utf-8")
    txt.write_text("b", encoding="utf-8")

    remove_lrc_files(api, str(base), str(lrc))

    assert lrc.exists()
    assert not txt.exists()


# ---------------------------------------------------------------------------
# has_matching_audio
# ---------------------------------------------------------------------------

def test_has_matching_audio(tmp_path: Path, make_api: Callable[..., Any]) -> None:
    api = make_api()
    (tmp_path / "song.mp3").write_text("", encoding="utf-8")

    assert has_matching_audio(api, str(tmp_path / "song"))
    assert not has_matching_audio(api, str(tmp_path / "other"))


def test_has_matching_audio_normalizes_extension(
    tmp_path: Path, make_api: Callable[..., Any]
) -> None:
    api = make_api(extensions=["mp3"])
    (tmp_path / "song.mp3").write_text("", encoding="utf-8")

    assert has_matching_audio(api, str(tmp_path / "song"))


@pytest.mark.skipif(os.name != "nt", reason="Windows-only path semantics")
def test_has_matching_audio_forward_slash_windows(
    tmp_path: Path, make_api: Callable[..., Any]
) -> None:
    """Forward-slash base paths must still find the audio file on Windows."""
    api = make_api()
    (tmp_path / "song.mp3").write_text("", encoding="utf-8")
    base = str(tmp_path / "song").replace("\\", "/")

    assert has_matching_audio(api, base)


# ---------------------------------------------------------------------------
# find_orphaned_sidecars
# ---------------------------------------------------------------------------

def test_find_orphaned_sidecars(tmp_path: Path, make_api: Callable[..., Any]) -> None:
    api = make_api(config={"plain_as_txt": False})
    (tmp_path / "song.mp3").write_text("", encoding="utf-8")
    (tmp_path / "song.lrc").write_text("", encoding="utf-8")
    (tmp_path / "orphan.lrc").write_text("", encoding="utf-8")
    (tmp_path / "plain.txt").write_text("", encoding="utf-8")

    assert find_orphaned_sidecars(api, str(tmp_path)) == [str(tmp_path / "orphan.lrc")]


def test_find_orphaned_sidecars_case_sensitive(
    tmp_path: Path, make_api: Callable[..., Any]
) -> None:
    api = make_api(config={"plain_as_txt": False})
    (tmp_path / "Song.MP3").write_text("", encoding="utf-8")
    (tmp_path / "song.lrc").write_text("", encoding="utf-8")

    assert find_orphaned_sidecars(api, str(tmp_path)) == [str(tmp_path / "song.lrc")]


def test_find_orphaned_sidecars_txt(
    tmp_path: Path, make_api: Callable[..., Any]
) -> None:
    api = make_api(config={"plain_as_txt": True})
    (tmp_path / "song.mp3").write_text("", encoding="utf-8")
    (tmp_path / "orphan.txt").write_text("", encoding="utf-8")
    (tmp_path / "stale.lrc").write_text("", encoding="utf-8")

    result = sorted(find_orphaned_sidecars(api, str(tmp_path)))
    expected = sorted([str(tmp_path / "orphan.txt"), str(tmp_path / "stale.lrc")])
    assert result == expected


def test_find_orphaned_sidecars_missing_dir(
    tmp_path: Path, make_api: Callable[..., Any]
) -> None:
    api = make_api()
    assert find_orphaned_sidecars(api, str(tmp_path / "nope")) == []
    assert api.logger.warnings


def test_find_orphaned_sidecars_no_formats(
    tmp_path: Path, make_api: Callable[..., Any]
) -> None:
    api = make_api(config={"plain_as_txt": False}, extensions=[])
    (tmp_path / "orphan.lrc").write_text("", encoding="utf-8")

    assert find_orphaned_sidecars(api, str(tmp_path)) == []
    assert api.logger.warnings


# ---------------------------------------------------------------------------
# remove_sidecars
# ---------------------------------------------------------------------------

def test_remove_sidecars(tmp_path: Path, make_api: Callable[..., Any]) -> None:
    api = make_api()
    first = tmp_path / "a.lrc"
    second = tmp_path / "b.lrc"
    first.write_text("", encoding="utf-8")
    second.write_text("", encoding="utf-8")

    removed = remove_sidecars(
        api, [str(first), str(second), str(tmp_path / "missing.lrc")]
    )

    assert removed == 2
    assert not first.exists()
    assert not second.exists()


# ---------------------------------------------------------------------------
# scan_orphaned_sidecars
# ---------------------------------------------------------------------------

def test_scan_orphaned_sidecars_runs_in_task(
    tmp_path: Path, make_api: Callable[..., Any], monkeypatch: Any
) -> None:
    api = make_api(config={"plain_as_txt": False})
    (tmp_path / "song.mp3").write_text("", encoding="utf-8")
    (tmp_path / "orphan.lrc").write_text("", encoding="utf-8")

    captured: dict[str, Any] = {}

    def fake_run_task(func: Callable[[], Any], next_func: Any) -> None:
        captured["worker"] = func
        captured["next"] = next_func

    monkeypatch.setattr("src.common.files.run_task", fake_run_task)

    delivered: list[Any] = []

    class _Cb:
        def __call__(
            self, result: list[str] | None = None, error: BaseException | None = None
        ) -> None:
            delivered.append((result, error))

    callback = _Cb()
    scan_orphaned_sidecars(api, str(tmp_path), callback)

    # The scan runs as the worker task, and our callback is the completion hook.
    assert captured["next"] is callback
    assert captured["worker"]() == [str(tmp_path / "orphan.lrc")]

    # run_task is responsible for delivering the result back to the callback.
    captured["next"](result=captured["worker"]())
    assert delivered == [([str(tmp_path / "orphan.lrc")], None)]
