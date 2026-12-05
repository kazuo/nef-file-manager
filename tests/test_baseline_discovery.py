"""Baseline suite: discovery and grouping (docs/specs/system/discovery.md)."""
import pytest

from nef_file_manager.core import organize_raw_files

DAY = "2023/2023-07-15"


@pytest.fixture
def card(tmp_path, make_tree):
    return lambda paths: make_tree(tmp_path / "card", paths)


def _primaries(calls):
    return sorted(p for call in calls for p in call)


# DISC-1
def test_nested_folders_and_mixed_types_are_indexed(card, tmp_path, tree_listing, fake_exif):
    c = card(["a/b/A.NEF", "c/B.MP4", "d/notes.txt"])
    fake_exif()

    organize_raw_files(str(c), str(tmp_path / "out"))

    assert tree_listing(tmp_path / "out") == [f"{DAY}/A.NEF", f"{DAY}/B.MP4"]
    assert tree_listing(c) == ["d/notes.txt"]


# DISC-2 / SAFE-3
@pytest.mark.parametrize("copy_only", [False, True])
def test_rejected_folders_are_skipped_case_sensitively(card, tmp_path, tree_listing, fake_exif, copy_only):
    c = card(["_Rejected/A.NEF", "a/_Rejected/b/X.NEF", "x/_rejected/C.NEF", "my_Rejected/D.NEF"])
    fake_exif()

    organize_raw_files(str(c), str(tmp_path / "out"), copy_only=copy_only)

    assert tree_listing(tmp_path / "out") == [f"{DAY}/C.NEF", f"{DAY}/D.NEF"]
    assert (c / "_Rejected/A.NEF").read_text() == "_Rejected/A.NEF"
    assert (c / "a/_Rejected/b/X.NEF").read_text() == "a/_Rejected/b/X.NEF"


# DISC-3 / OUT-3
def test_empty_source(tmp_path, fake_exif, capsys):
    (tmp_path / "card").mkdir()
    calls = fake_exif()

    result = organize_raw_files(str(tmp_path / "card"), str(tmp_path / "out"))

    out = capsys.readouterr().out
    assert "No files found to organize." in out
    assert "ORGANIZATION SUMMARY" not in out
    assert result.complete and calls == []


# GRP-1
def test_same_stem_same_folder_is_one_group(card, tmp_path, tree_listing, fake_exif):
    c = card(["A.NEF", "A.JPG"])
    calls = fake_exif()

    organize_raw_files(str(c), str(tmp_path / "out"))

    assert _primaries(calls) == [str(c / "A.NEF")]
    assert tree_listing(tmp_path / "out") == [f"{DAY}/A.JPG", f"{DAY}/A.NEF"]


def test_same_stem_in_two_folders_is_two_groups(card, tmp_path, fake_exif):
    c = card(["1/B.NEF", "2/B.NEF"])
    calls = fake_exif()

    organize_raw_files(str(c), str(tmp_path / "out"))

    assert _primaries(calls) == [str(c / "1/B.NEF"), str(c / "2/B.NEF")]


def test_grouping_is_case_sensitive(card, tmp_path, fake_exif):
    c = card(["E.NEF", "e.jpg"])
    calls = fake_exif()

    organize_raw_files(str(c), str(tmp_path / "out"))

    # calls[0] is the card's batch; a later call may read the library for KD-2 pairing
    assert sorted(calls[0]) == [str(c / "E.NEF"), str(c / "e.jpg")]


# GRP-2 (remaining pairs; others in test_kd5_nikon_formats.py)
@pytest.mark.parametrize("files, primary", [
    (["A.JPG", "A.NEF"], "A.NEF"),
    (["A.HIF", "A.JPG"], "A.JPG"),
    (["A.MOV", "A.HIF"], "A.HIF"),
    (["A.MOV", "A.NEF"], "A.NEF"),
])
def test_primary_priority_pairs(card, tmp_path, fake_exif, files, primary):
    c = card(files)
    calls = fake_exif()

    organize_raw_files(str(c), str(tmp_path / "out"))

    assert _primaries(calls) == [str(c / primary)]


# GRP-4 / OUT-3
def test_no_supported_files(card, tmp_path, fake_exif, capsys):
    c = card(["notes.txt", "B.xmp"])
    calls = fake_exif()

    result = organize_raw_files(str(c), str(tmp_path / "out"))

    out = capsys.readouterr().out
    assert "No RAW/Image files found in groups." in out
    assert "ORGANIZATION SUMMARY" not in out
    assert calls == [] and result.complete


# GRP-5
def test_sidecar_travels_but_double_suffix_does_not(card, tmp_path, tree_listing, fake_exif):
    c = card(["B.NEF", "B.xmp", "B.NEF.xmp"])
    fake_exif()

    organize_raw_files(str(c), str(tmp_path / "out"))

    assert tree_listing(tmp_path / "out") == [f"{DAY}/B.NEF", f"{DAY}/B.xmp"]
    assert tree_listing(c) == ["B.NEF.xmp"]
