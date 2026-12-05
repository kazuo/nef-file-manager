"""Baseline suite: metadata and date selection (docs/specs/system/metadata.md)."""
import shutil
from datetime import datetime

import pytest

from nef_file_manager import core, metadata
from nef_file_manager.core import get_batch_exif, get_image_datetime, organize_raw_files


# META-1
def test_empty_list_does_not_run_exiftool(monkeypatch):
    def run(*a, **k):
        raise AssertionError("exiftool must not run")
    monkeypatch.setattr(metadata.subprocess, "run", run)
    assert get_batch_exif([]) == {}


# META-3
def test_metadata_message_counts_groups(tmp_path, make_tree, fake_exif, capsys):
    card = make_tree(tmp_path / "card", ["A.NEF", "A.JPG", "B.NEF"])
    fake_exif()
    organize_raw_files(str(card), str(tmp_path / "out"))
    assert "Extracting metadata for 2 file groups..." in capsys.readouterr().out


# META-4 (pipeline after total failure) / ENV-2
def test_total_metadata_failure_leaves_everything(tmp_path, make_tree, tree_listing, monkeypatch, capsys):
    card = make_tree(tmp_path / "card", ["A.NEF", "A.JPG", "B.NEF"])

    def no_exiftool(cmd, **k):
        raise FileNotFoundError(cmd[0])
    monkeypatch.setattr(metadata.subprocess, "run", no_exiftool)

    result = organize_raw_files(str(card), str(tmp_path / "out"))

    assert tree_listing(card) == ["A.JPG", "A.NEF", "B.NEF"]
    assert not result.complete and result.files_not_imported == 3
    out = capsys.readouterr().out
    assert "Error during batch metadata extraction" in out
    assert "ORGANIZATION SUMMARY" in out and "Files moved:           0" in out


# META (integration): real exiftool
@pytest.mark.integration
def test_real_exiftool_reads_create_date(tmp_path, dated_jpeg):
    jpg = dated_jpeg(tmp_path / "A.JPG", "2024:02:29 23:59:59")

    result = get_batch_exif([str(jpg)])

    assert result[str(jpg)]["CreateDate"] == "2024:02:29 23:59:59"
    assert get_image_datetime(result[str(jpg)]) == datetime(2024, 2, 29, 23, 59, 59)


# DATE-1
def test_create_date_wins():
    exif = {"CreateDate": "2023:01:01 01:00:00", "DateTimeOriginal": "2023:02:02 02:00:00",
            "ModifyDate": "2023:03:03 03:00:00"}
    assert get_image_datetime(exif) == datetime(2023, 1, 1, 1)


def test_invalid_earlier_field_falls_through():
    assert get_image_datetime({"CreateDate": "0000:00:00 00:00:00", "ModifyDate": "2023:03:03 03:00:00"}) \
        == datetime(2023, 3, 3, 3)


@pytest.mark.parametrize("exif", [{}, {"Make": "NIKON", "SourceFile": "x"}])
def test_no_date_fields(exif):
    assert get_image_datetime(exif) is None


# DATE-2
@pytest.mark.parametrize("value, expected", [
    (["2023:07:15 10:00:00", "2020:01:01 00:00:00"], datetime(2023, 7, 15, 10)),
    ("2023:01:15 10:30:00+02:00", datetime(2023, 1, 15, 10, 30)),
    ("2023:01:15 10:30:00.123", datetime(2023, 1, 15, 10, 30)),
    ("2023:01:15 10:30", None),
])
def test_value_forms(value, expected):
    assert get_image_datetime({"CreateDate": value}) == expected


@pytest.mark.parametrize("bad", [None, 20230715, 3.5])
def test_non_string_falls_through(bad):
    assert get_image_datetime({"CreateDate": bad, "ModifyDate": "2023:03:03 03:00:00"}) == datetime(2023, 3, 3, 3)


# DATE (test data list in testing.md): boundaries
@pytest.mark.parametrize("value, expected", [
    ("2023:12:31 23:59:59", datetime(2023, 12, 31, 23, 59, 59)),
    ("2024:01:01 00:00:00", datetime(2024, 1, 1)),
    ("2024:02:29 12:00:00", datetime(2024, 2, 29, 12)),
    ("2023:02:29 12:00:00", None),
])
def test_boundaries(value, expected):
    assert get_image_datetime({"CreateDate": value}) == expected


# META-2
def test_items_without_source_file_are_dropped(monkeypatch):
    import json
    from types import SimpleNamespace
    out = json.dumps([{"SourceFile": "/a/A.NEF", "CreateDate": "2023:07:15 10:00:00"}, {"CreateDate": "x"}])
    monkeypatch.setattr(metadata.subprocess, "run", lambda *a, **k: SimpleNamespace(stdout=out, stderr="", returncode=0))
    assert list(get_batch_exif(["/a/A.NEF"])) == ["/a/A.NEF"]
