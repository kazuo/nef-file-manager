"""End-to-end scenarios E2E-1..5 (docs/specs/testing.md), on the worked example in overview.md.
Filesystem layer: real files, no mocks of Path/shutil/os."""
import os
import shutil

import pytest

from nef_file_manager.core import organize_raw_files

needs_rsync = pytest.mark.skipif(shutil.which("rsync") is None, reason="rsync not installed")

EXAMPLE = [
    "100NCD90/DSC_0001.NEF", "100NCD90/DSC_0001.JPG", "100NCD90/DSC_0001.xmp",
    "100NCD90/DSC_0002.MOV", "_Rejected/DSC_0003.NEF", "notes.txt",
]
DATES = {"DSC_0001": "2023:07:15 10:00:00", "DSC_0002": "2023:07:16 09:00:00"}
EXPECTED_TARGET = [
    "2023/2023-07-15/DSC_0001.JPG", "2023/2023-07-15/DSC_0001.NEF", "2023/2023-07-15/DSC_0001.xmp",
    "2023/2023-07-16/DSC_0002.MOV",
]


def _summary(out):
    return out[out.index("ORGANIZATION SUMMARY"):]


# E2E-1
def test_e2e1_happy_path_move(tmp_path, make_tree, tree_listing, fake_exif, capsys):
    card = make_tree(tmp_path / "card", EXAMPLE)
    out = tmp_path / "out"
    fake_exif(DATES)

    result = organize_raw_files(str(card), str(out))

    assert tree_listing(out) == EXPECTED_TARGET
    assert tree_listing(card) == ["_Rejected/DSC_0003.NEF", "notes.txt"]
    assert (out / "2023/2023-07-15/DSC_0001.NEF").read_text() == "100NCD90/DSC_0001.NEF"
    assert result.complete
    summary = _summary(capsys.readouterr().out)
    for line in ["File groups processed: 2", "Files moved:           4", "Folders created:       2",
                 "Unsupported groups:    1", "Result:                complete"]:
        assert line in summary, line


# E2E-2
@needs_rsync
def test_e2e2_happy_path_copy(tmp_path, make_tree, tree_listing, tree_bytes, fake_exif, capsys):
    card = make_tree(tmp_path / "card", EXAMPLE)
    before = tree_bytes(card)
    out = tmp_path / "out"
    fake_exif(DATES)

    result = organize_raw_files(str(card), str(out), copy_only=True)

    assert tree_bytes(card) == before
    assert tree_listing(out) == EXPECTED_TARGET
    assert result.complete and result.files_transferred == 4
    assert "Files copied:          4" in _summary(capsys.readouterr().out)


# E2E-3
@needs_rsync
def test_e2e3_rerun_is_idempotent(tmp_path, make_tree, tree_bytes, fake_exif, capsys):
    card = make_tree(tmp_path / "card", EXAMPLE)
    out = tmp_path / "out"
    fake_exif(DATES)
    organize_raw_files(str(card), str(out), copy_only=True)
    first = tree_bytes(out)
    capsys.readouterr()

    result = organize_raw_files(str(card), str(out), copy_only=True)

    assert tree_bytes(out) == first
    assert result.complete
    summary = _summary(capsys.readouterr().out)
    for line in ["Files copied:          0", "Files already present: 4", "Folders created:       0",
                 "Files failed:          0", "Groups renamed:        0"]:
        assert line in summary, line


# E2E-4 (real failure, no mocks: an unreadable file makes rsync fail)
@needs_rsync
@pytest.mark.skipif(getattr(os, "geteuid", lambda: -1)() == 0, reason="root can read a chmod 000 file")
def test_e2e4_mixed_failures(tmp_path, make_tree, tree_listing, fake_exif, capsys):
    card = make_tree(tmp_path / "card", [
        "OK1.NEF", "OK1.JPG",            # fine
        "NODATE.NEF",                    # metadata without a usable date
        "NOMETA.NEF", "NOMETA.xmp",      # no metadata at all
        "FAIL.NEF", "FAIL.JPG",          # FAIL.JPG can't be read
        "OK2.MOV",                       # fine, other day
    ])
    fake_exif({"NODATE": "", "NOMETA": None, "OK2": "2023:07:16 09:00:00"})
    (card / "FAIL.JPG").chmod(0o000)
    try:
        result = organize_raw_files(str(card), str(tmp_path / "out"), copy_only=True)
    finally:
        (card / "FAIL.JPG").chmod(0o644)

    assert tree_listing(tmp_path / "out") == [
        "2023/2023-07-15/FAIL.NEF", "2023/2023-07-15/OK1.JPG", "2023/2023-07-15/OK1.NEF",
        "2023/2023-07-16/OK2.MOV",
    ]
    assert result.files_failed == [card / "FAIL.JPG"]
    assert not result.complete and result.files_not_imported == 4
    summary = _summary(capsys.readouterr().out)
    for line in ["File groups processed: 5", "Files copied:          4", "Files failed:          1",
                 "Groups no metadata:    1", "Groups no date:        1", "Folders created:       2",
                 "Result:                INCOMPLETE (4 file(s) not imported)"]:
        assert line in summary, line
    assert not any(p.name.endswith(".partial") for p in (tmp_path / "out").rglob("*"))


# E2E-5
@pytest.mark.integration
@needs_rsync
def test_e2e5_real_exiftool_and_rsync(tmp_path, dated_jpeg, tree_listing):
    dated_jpeg(tmp_path / "card/DCIM/100NZ6_3/DSC_0001.JPG", "2023:12:31 23:59:59")
    dated_jpeg(tmp_path / "card/DCIM/100NZ6_3/DSC_0002.JPG", "2024:01:01 00:00:00")
    (tmp_path / "card/DCIM/100NZ6_3/DSC_0001.xmp").write_text("<x/>")

    result = organize_raw_files(str(tmp_path / "card"), str(tmp_path / "out"), copy_only=True)

    assert result.complete
    assert tree_listing(tmp_path / "out") == [
        "2023/2023-12-31/DSC_0001.JPG", "2023/2023-12-31/DSC_0001.xmp", "2024/2024-01-01/DSC_0002.JPG",
    ]
