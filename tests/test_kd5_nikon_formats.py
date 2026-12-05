"""KD-5: every media file a Nikon Z6III / Z5IIC / Z8 writes is transferred.
Spec: docs/specs/system/discovery.md (GRP-2, GRP-3), metadata.md (META-6)
"""
import os
import shutil
from datetime import datetime

import pytest

from nef_file_manager.core import get_image_datetime, organize_raw_files

pytestmark = pytest.mark.skipif(shutil.which("rsync") is None, reason="rsync not installed")
DAY = "2023/2023-07-15"


def _set_mtime(path, dt):
    ts = dt.timestamp()
    os.utime(path, (ts, ts))


# GRP-2: case-insensitive, Nikon set
@pytest.mark.parametrize("name", ["A.NEF", "A.nef", "A.Nef", "A.JPG", "A.jpeg", "A.HIF", "A.heif", "A.HEIC",
                                  "A.MOV", "A.MP4", "A.mp4"])
def test_supported_extensions_are_transferred(tmp_path, make_tree, tree_listing, fake_exif, name):
    card = make_tree(tmp_path / "card", [name])
    calls = fake_exif()

    organize_raw_files(str(card), str(tmp_path / "out"))

    assert tree_listing(tmp_path / "out") == [f"{DAY}/{name}"]
    assert calls == [[str(card / name)]]


@pytest.mark.parametrize("files, primary", [
    (["A.MP4", "A.nef"], "A.nef"),
    (["A.HEIC", "A.jpeg"], "A.jpeg"),
    (["A.MP4", "A.MOV"], "A.MOV"),
    (["A.NEV", "A.MP4"], "A.MP4"),
])
def test_primary_priority(tmp_path, make_tree, tree_listing, fake_exif, files, primary):
    card = make_tree(tmp_path / "card", files)
    calls = fake_exif()

    organize_raw_files(str(card), str(tmp_path / "out"))

    assert calls == [[str(card / primary)]]
    assert tree_listing(tmp_path / "out") == sorted(f"{DAY}/{f}" for f in files)


# META-6 / DATE-4: NEV dated from file modified time, never sent to exiftool
def test_nev_uses_file_modified_time(tmp_path, make_tree, tree_listing, fake_exif, capsys):
    card = make_tree(tmp_path / "card", ["DSC_0001.NEV", "DSC_0001.WAV", "DSC_0002.NEF"])
    _set_mtime(card / "DSC_0001.NEV", datetime(2024, 2, 29, 23, 30, 0))
    calls = fake_exif()

    organize_raw_files(str(card), str(tmp_path / "out"))

    assert calls == [[str(card / "DSC_0002.NEF")]]
    assert tree_listing(tmp_path / "out") == [
        "2023/2023-07-15/DSC_0002.NEF",
        "2024/2024-02-29/DSC_0001.NEV",
        "2024/2024-02-29/DSC_0001.WAV",
    ]
    assert "Using file modified time for DSC_0001.NEV" in capsys.readouterr().out


def test_only_nev_files_skip_exiftool(tmp_path, make_tree, tree_listing, fake_exif):
    card = make_tree(tmp_path / "card", ["A.NEV"])
    _set_mtime(card / "A.NEV", datetime(2025, 1, 2, 3, 4, 5))
    calls = fake_exif()

    organize_raw_files(str(card), str(tmp_path / "out"))

    assert all(call == [] for call in calls)
    assert tree_listing(tmp_path / "out") == ["2025/2025-01-02/A.NEV"]


def test_file_modify_date_is_last_resort():
    assert get_image_datetime({"FileModifyDate": "2024:02:29 23:30:00"}) == datetime(2024, 2, 29, 23, 30)
    assert get_image_datetime({"CreateDate": "2023:07:15 10:00:00", "FileModifyDate": "2024:02:29 23:30:00"}) \
        == datetime(2023, 7, 15, 10, 0)


# GRP-3: groups left behind are reported (hidden files excepted)
def test_unsupported_groups_are_reported(tmp_path, make_tree, tree_listing, fake_exif, capsys):
    card = make_tree(tmp_path / "card", ["A.NEF", "notes.txt", "B.ARW", ".DS_Store"])
    fake_exif()

    organize_raw_files(str(card), str(tmp_path / "out"))

    assert tree_listing(card) == [".DS_Store", "B.ARW", "notes.txt"]
    out = capsys.readouterr().out
    assert f"Left in place (unsupported type): {card / 'B.ARW'}" in out
    assert f"Left in place (unsupported type): {card / 'notes.txt'}" in out
    assert ".DS_Store" not in out
    assert "Unsupported groups:    2" in out
