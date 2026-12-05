"""Baseline suite: destination, transfer, summary (docs/specs/system/transfer.md, ENV-4)."""
import os
import re
import shutil

import pytest

from nef_file_manager.core import TransferOutcome, create_folder, organize_raw_files, transfer_single_file

DAY = "2023/2023-07-15"
needs_rsync = pytest.mark.skipif(shutil.which("rsync") is None, reason="rsync not installed")


# DEST-1/2 (replaces the mock-only test_create_folder)
def test_create_folder_real(tmp_path):
    path, created = create_folder({"CreateDate": "2023:07:15 10:00:00"}, str(tmp_path))
    assert path == str(tmp_path / "2023" / "2023-07-15")
    assert created is True and (tmp_path / "2023" / "2023-07-15").is_dir()


# DEST-3
def test_created_flag_sequence(tmp_path):
    base = str(tmp_path)
    assert create_folder({"CreateDate": "2023:07:15 10:00:00"}, base)[1] is True
    assert create_folder({"CreateDate": "2023:07:15 18:00:00"}, base)[1] is False   # same date
    assert create_folder({"CreateDate": "2023:07:16 08:00:00"}, base)[1] is True    # new date, same year
    assert create_folder({"CreateDate": "2024:01:01 00:00:00"}, base)[1] is True    # new year


def test_created_counts_only_the_date_folder(tmp_path, capsys):
    (tmp_path / "2023").mkdir()
    assert create_folder({"CreateDate": "2023:07:15 10:00:00"}, str(tmp_path))[1] is True
    assert "Creating new folder" in capsys.readouterr().out

    assert create_folder({"CreateDate": "2023:07:15 10:00:00"}, str(tmp_path))[1] is False
    assert "Creating new folder" not in capsys.readouterr().out


# DEST-4
def test_no_date_creates_nothing(tmp_path):
    assert create_folder({"ModifyDate": "garbage"}, str(tmp_path)) == (None, False)
    assert list(tmp_path.iterdir()) == []


# DEST: padding and day boundary
@pytest.mark.parametrize("date, folder", [
    ("2023:01:05 09:00:00", "2023/2023-01-05"),
    ("2023:12:31 23:59:59", "2023/2023-12-31"),
    ("2024:01:01 00:00:00", "2024/2024-01-01"),
])
def test_folder_naming(tmp_path, date, folder):
    assert create_folder({"CreateDate": date}, str(tmp_path))[0] == str(tmp_path / folder)


# XFER-1
def test_group_without_metadata_is_left_whole(tmp_path, make_tree, tree_listing, fake_exif, capsys):
    card = make_tree(tmp_path / "card", ["A.NEF", "A.JPG", "A.xmp", "B.NEF"])
    fake_exif({"A": None})

    organize_raw_files(str(card), str(tmp_path / "out"))

    assert tree_listing(card) == ["A.JPG", "A.NEF", "A.xmp"]
    assert tree_listing(tmp_path / "out") == [f"{DAY}/B.NEF"]
    assert f"Could not get metadata for {card / 'A.NEF'}" in capsys.readouterr().out


# XFER-3
def test_group_lands_together_and_dates_split(tmp_path, make_tree, tree_listing, fake_exif):
    card = make_tree(tmp_path / "card", ["sub/A.NEF", "sub/A.JPG", "sub/A.xmp", "B.NEF"])
    fake_exif({"B": "2023:07:16 08:00:00"})

    organize_raw_files(str(card), str(tmp_path / "out"))

    assert tree_listing(tmp_path / "out") == [
        f"{DAY}/A.JPG", f"{DAY}/A.NEF", f"{DAY}/A.xmp", "2023/2023-07-16/B.NEF",
    ]


# XFER-4
@needs_rsync
@pytest.mark.parametrize("copy_only, verb", [(False, "Moving"), (True, "Copying")])
def test_per_file_message(tmp_path, copy_only, verb, capsys):
    src = tmp_path / "A.NEF"
    src.write_text("x")
    (tmp_path / "out").mkdir()

    transfer_single_file(src, str(tmp_path / "out"), copy_only=copy_only)

    assert f"{verb}: A.NEF -> {tmp_path / 'out'}" in capsys.readouterr().out


# XFER-8
def test_empty_source_folders_remain(tmp_path, make_tree, fake_exif):
    card = make_tree(tmp_path / "card", ["DCIM/100NZ6_3/A.NEF"])
    fake_exif()

    organize_raw_files(str(card), str(tmp_path / "out"))

    assert (card / "DCIM" / "100NZ6_3").is_dir()
    assert list((card / "DCIM" / "100NZ6_3").iterdir()) == []


# OUT-1 / OUT-2
def _summary(out):
    return out[out.index("ORGANIZATION SUMMARY"):]


@needs_rsync
@pytest.mark.parametrize("copy_only, word", [(False, "moved"), (True, "copied")])
def test_summary_block(tmp_path, make_tree, fake_exif, fixed_clock, capsys, copy_only, word):
    card = make_tree(tmp_path / "card", ["A.NEF", "A.JPG", "A.xmp", "B.NEF", "B.JPG", "B.xmp"])
    fake_exif({"B": None})

    organize_raw_files(str(card), str(tmp_path / "out"), copy_only=copy_only)

    summary = _summary(capsys.readouterr().out)
    for line in [
        "File groups processed: 2",          # counts every group with a primary, incl. skipped B
        f"Files {word}:".ljust(23) + "3",
        "Folders created:       1",
        "Groups no metadata:    1",
        "Indexing phase:        0.00s",
        "Metadata phase:        0.00s",
        "Transfer phase:        0.00s",
        "Result:                INCOMPLETE (3 file(s) not imported)",
    ]:
        assert line in summary, line
    # start_time is taken with the real clock (dataclass default), so under fixed_clock the
    # total is meaningless; only its format is checked.
    assert re.search(r"Total time elapsed:    -?\d+\.\d\ds", summary)


# ENV-4: platforms without os.chflags
@needs_rsync
@pytest.mark.parametrize("copy_only", [False, True])
def test_missing_chflags_is_tolerated(tmp_path, monkeypatch, copy_only):
    def no_chflags(*a, **k):
        raise AttributeError("chflags")
    monkeypatch.setattr(os, "chflags", no_chflags)
    src = tmp_path / "A.NEF"
    src.write_text("x")
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "A.NEF").write_text("old")      # forces the dest flag-clearing path too

    assert transfer_single_file(src, str(tmp_path / "out"), copy_only=copy_only) is TransferOutcome.TRANSFERRED
    assert (tmp_path / "out" / "A.NEF").read_text() == "x"


# OUT-1: every summary value starts in the same column
@needs_rsync
@pytest.mark.parametrize("copy_only", [False, True])
def test_summary_values_are_aligned(tmp_path, make_tree, fake_exif, capsys, copy_only):
    card = make_tree(tmp_path / "card", ["A.NEF", "B.NEF"])
    fake_exif({"B": None})

    organize_raw_files(str(card), str(tmp_path / "out"), copy_only=copy_only)

    lines = [l for l in _summary(capsys.readouterr().out).splitlines() if ":" in l]
    assert len(lines) >= 14
    columns = {len(l) - len(l.split(":", 1)[1].lstrip()) for l in lines}
    assert columns == {23}, lines
