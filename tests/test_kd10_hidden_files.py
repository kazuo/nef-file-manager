"""KD-10: hidden files and folders (AppleDouble ._*, .Trashes, .Spotlight-V100, ...) are never touched.
Spec: docs/specs/changes/2026-12-04-kd-10-hidden-files/delta.md
"""
import shutil

import pytest

from nef_file_manager.core import organize_raw_files

pytestmark = pytest.mark.skipif(shutil.which("rsync") is None, reason="rsync not installed")
HIDDEN = [
    "._DSC_0001.NEF", "._DSC_0002.NEV", ".DS_Store", ".DSC_0003.NEF.partial",
    ".Trashes/501/DSC_0009.NEF",
    ".Spotlight-V100/Store-V2/0.indexGroups",
    "DCIM/100NZ6_3/._DSC_0004.JPG",
]


@pytest.mark.parametrize("copy_only", [False, True])
def test_hidden_files_and_folders_are_ignored(tmp_path, make_tree, tree_listing, fake_exif, capsys, copy_only):
    card = make_tree(tmp_path / "card", HIDDEN + ["DSC_0001.NEF", "DCIM/100NZ6_3/DSC_0004.JPG"])
    calls = fake_exif()

    organize_raw_files(str(card), str(tmp_path / "out"), copy_only=copy_only)

    assert tree_listing(tmp_path / "out") == ["2023/2023-07-15/DSC_0001.NEF", "2023/2023-07-15/DSC_0004.JPG"]
    assert sorted(p for c in calls for p in c) == sorted([str(card / "DSC_0001.NEF"), str(card / "DCIM/100NZ6_3/DSC_0004.JPG")])
    for rel in HIDDEN:
        assert (card / rel).read_text() == rel
    out = capsys.readouterr().out
    assert "Left in place" not in out
    assert "Unsupported groups:    0" in out


def test_only_hidden_files_means_nothing_to_do(tmp_path, make_tree, fake_exif, capsys):
    card = make_tree(tmp_path / "card", HIDDEN)
    calls = fake_exif()

    organize_raw_files(str(card), str(tmp_path / "out"))

    assert calls == []
    assert "No files found to organize." in capsys.readouterr().out
