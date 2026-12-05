"""KD-2: different files with the same name must never overwrite each other.
Spec: docs/specs/changes/2026-12-04-kd-2-rename-on-conflict/delta.md
"""
import shutil

import pytest

from nef_file_manager.core import organize_raw_files

pytestmark = pytest.mark.skipif(shutil.which("rsync") is None, reason="rsync not installed")
DAY = "2023/2023-07-15"


@pytest.mark.parametrize("copy_only", [False, True])
def test_conflicting_group_is_renamed_as_a_whole(tmp_path, make_tree, tree_listing, fake_exif, capsys, copy_only):
    card = make_tree(tmp_path / "card", [
        "100/DSC_0001.NEF", "100/DSC_0001.JPG",
        "101/DSC_0001.NEF", "101/DSC_0001.JPG", "101/DSC_0001.xmp",
    ])
    out = tmp_path / "out"
    fake_exif()

    organize_raw_files(str(card), str(out), copy_only=copy_only)

    assert tree_listing(out) == sorted(f"{DAY}/{n}" for n in [
        "DSC_0001.NEF", "DSC_0001.JPG",
        "DSC_0001_1.NEF", "DSC_0001_1.JPG", "DSC_0001_1.xmp",
    ])
    # Each file kept its own content (content == original relative path), and pairs stayed together
    contents = {(out / DAY / n).read_text() for n in ["DSC_0001.NEF", "DSC_0001_1.NEF"]}
    assert contents == {"100/DSC_0001.NEF", "101/DSC_0001.NEF"}
    for stem in ["DSC_0001", "DSC_0001_1"]:
        nef_dir = (out / DAY / f"{stem}.NEF").read_text().split("/")[0]
        assert (out / DAY / f"{stem}.JPG").read_text().split("/")[0] == nef_dir

    text = capsys.readouterr().out
    assert "Name conflict" in text and "DSC_0001 -> DSC_0001_1" in text
    assert "Groups renamed:        1" in text


def test_conflict_with_existing_library_file(tmp_path, make_tree, tree_listing, fake_exif):
    out = make_tree(tmp_path / "out", [f"{DAY}/A.NEF", f"{DAY}/A_1.NEF"])
    card = make_tree(tmp_path / "card", ["A.NEF"])
    fake_exif()

    organize_raw_files(str(card), str(out))

    assert tree_listing(out) == [f"{DAY}/A.NEF", f"{DAY}/A_1.NEF", f"{DAY}/A_2.NEF"]
    assert (out / DAY / "A_2.NEF").read_text() == "A.NEF"
    assert (out / DAY / "A.NEF").read_text() == f"{DAY}/A.NEF"


def test_identical_file_is_already_imported_copy(tmp_path, make_tree, tree_listing, fake_exif, capsys):
    card = make_tree(tmp_path / "card", ["A.NEF"])
    out = tmp_path / "out"
    (out / DAY).mkdir(parents=True)
    shutil.copy(card / "A.NEF", out / DAY / "A.NEF")
    fake_exif()

    organize_raw_files(str(card), str(out), copy_only=True)

    assert tree_listing(out) == [f"{DAY}/A.NEF"]
    text = capsys.readouterr().out
    assert "Already imported: A.NEF" in text
    assert "Name conflict" not in text


def test_identical_file_move_removes_card_copy(tmp_path, make_tree, tree_listing, fake_exif):
    card = make_tree(tmp_path / "card", ["A.NEF"])
    out = tmp_path / "out"
    (out / DAY).mkdir(parents=True)
    shutil.copy(card / "A.NEF", out / DAY / "A.NEF")
    fake_exif()

    organize_raw_files(str(card), str(out))

    assert tree_listing(out) == [f"{DAY}/A.NEF"]
    assert tree_listing(card) == []


def test_rerun_same_card_is_idempotent(tmp_path, make_tree, tree_listing, fake_exif, capsys):
    card = make_tree(tmp_path / "card", ["100/A.NEF", "101/A.NEF"])
    out = tmp_path / "out"
    fake_exif()

    organize_raw_files(str(card), str(out), copy_only=True)
    first = tree_listing(out)
    capsys.readouterr()
    organize_raw_files(str(card), str(out), copy_only=True)

    assert tree_listing(out) == first == [f"{DAY}/A.NEF", f"{DAY}/A_1.NEF"]
    text = capsys.readouterr().out
    assert "Name conflict" not in text
    assert "Files copied:          0" in text


# Review follow-ups: same name, different file type -> pair only if it is the same shot
SHOTS = {"100/DSC_0001.NEF": "2023:07:15 10:00:00", "101/DSC_0001.JPG": "2023:07:15 11:30:00"}


@pytest.mark.parametrize("copy_only", [False, True])
def test_different_shots_with_different_types_are_not_paired(tmp_path, make_tree, tree_listing, fake_exif, capsys, copy_only):
    card = make_tree(tmp_path / "card", list(SHOTS))
    out = tmp_path / "out"
    fake_exif(date_by_content=SHOTS)

    organize_raw_files(str(card), str(out), copy_only=copy_only)

    assert tree_listing(out) == [f"{DAY}/DSC_0001.NEF", f"{DAY}/DSC_0001_1.JPG"]
    assert "DSC_0001 -> DSC_0001_1" in capsys.readouterr().out


def test_unpaired_shots_rerun_is_idempotent(tmp_path, make_tree, tree_listing, fake_exif, capsys):
    card = make_tree(tmp_path / "card", list(SHOTS))
    out = tmp_path / "out"
    fake_exif(date_by_content=SHOTS)
    organize_raw_files(str(card), str(out), copy_only=True)
    first = tree_listing(out)
    capsys.readouterr()

    result = organize_raw_files(str(card), str(out), copy_only=True)

    assert tree_listing(out) == first
    assert result.files_already_present == 2 and result.files_transferred == 0
    assert "Name conflict" not in capsys.readouterr().out


@pytest.mark.parametrize("copy_only", [False, True])
def test_dual_slot_raw_and_jpeg_imported_separately_are_paired(tmp_path, make_tree, tree_listing, fake_exif, capsys, copy_only):
    """Z6III/Z8: RAW to slot 1, JPEG to slot 2, cards imported one at a time. Same shot -> one pair."""
    slot1 = make_tree(tmp_path / "slot1", ["DSC_0001.NEF"])
    slot2 = make_tree(tmp_path / "slot2", ["DSC_0001.JPG"])
    out = tmp_path / "out"
    fake_exif()                       # both carry the same capture time

    organize_raw_files(str(slot1), str(out), copy_only=copy_only)
    organize_raw_files(str(slot2), str(out), copy_only=copy_only)

    assert tree_listing(out) == [f"{DAY}/DSC_0001.JPG", f"{DAY}/DSC_0001.NEF"]
    assert "Name conflict" not in capsys.readouterr().out


def test_unreadable_existing_time_keeps_shots_apart(tmp_path, make_tree, tree_listing, fake_exif):
    out = make_tree(tmp_path / "out", [f"{DAY}/DSC_0001.NEF"])
    card = make_tree(tmp_path / "card", ["DSC_0001.JPG"])
    fake_exif(date_by_content={f"{DAY}/DSC_0001.NEF": ""})   # library file: no readable date

    organize_raw_files(str(card), str(out))

    assert tree_listing(out) == [f"{DAY}/DSC_0001.NEF", f"{DAY}/DSC_0001_1.JPG"]


def test_new_sidecar_joins_its_already_imported_group(tmp_path, make_tree, tree_listing, fake_exif):
    card = make_tree(tmp_path / "card", ["A.NEF"])
    out = tmp_path / "out"
    fake_exif()
    organize_raw_files(str(card), str(out), copy_only=True)
    (card / "A.WAV").write_text("voice memo")

    organize_raw_files(str(card), str(out), copy_only=True)

    assert tree_listing(out) == [f"{DAY}/A.NEF", f"{DAY}/A.WAV"]


def test_dual_slot_second_card_uses_one_extra_exiftool_call(tmp_path, make_tree, tree_listing, fake_exif):
    """Capture times of library files are read once per date folder, not once per file."""
    names = [f"DSC_{i:04d}" for i in range(1, 51)]
    slot1 = make_tree(tmp_path / "slot1", [f"{n}.NEF" for n in names])
    slot2 = make_tree(tmp_path / "slot2", [f"{n}.JPG" for n in names])
    out = tmp_path / "out"
    calls = fake_exif()
    organize_raw_files(str(slot1), str(out))
    calls.clear()

    organize_raw_files(str(slot2), str(out))

    assert len(calls) <= 2          # the card's own batch + one read of the day folder
    assert len(tree_listing(out)) == 100
    assert not any("_1." in f for f in tree_listing(out))
