"""KD-1: source and target overlap must never destroy files.
Spec: docs/specs/system/discovery.md (DISC-4, DISC-5), cli.md (CLI-13), transfer.md (XFER-10)
"""
import sys

import pytest

from nef_file_manager import __main__ as cli
from nef_file_manager import core
from types import SimpleNamespace

from nef_file_manager.core import TransferOutcome, organize_raw_files, transfer_single_file

_DONE = SimpleNamespace(complete=True, files_not_imported=0)


# XFER-10
@pytest.mark.parametrize("copy_only", [False, True])
def test_transfer_onto_itself_keeps_file(tmp_path, capsys, copy_only):
    f = tmp_path / "A.NEF"
    f.write_text("original")

    assert transfer_single_file(f, str(tmp_path), copy_only=copy_only) is TransferOutcome.SKIPPED

    assert f.read_text() == "original"
    assert "Skipping A.NEF: already at destination" in capsys.readouterr().out


def test_transfer_onto_symlink_to_itself_keeps_file(tmp_path):
    src_dir, dest_dir = tmp_path / "src", tmp_path / "dest"
    src_dir.mkdir()
    dest_dir.mkdir()
    f = src_dir / "A.NEF"
    f.write_text("original")
    (dest_dir / "A.NEF").symlink_to(f)

    assert transfer_single_file(f, str(dest_dir)) is TransferOutcome.SKIPPED
    assert f.read_text() == "original"


# DISC-4
@pytest.mark.parametrize("copy_only", [False, True])
def test_source_inside_target_is_refused(tmp_path, make_tree, tree_listing, fake_exif, capsys, copy_only):
    target = tmp_path / "out"
    make_tree(target, ["2023/2023-07-15/A.NEF", "2023/2023-07-15/A.JPG"])
    calls = fake_exif()

    organize_raw_files(str(target / "2023" / "2023-07-15"), str(target), copy_only=copy_only)

    assert tree_listing(target) == ["2023/2023-07-15/A.JPG", "2023/2023-07-15/A.NEF"]
    assert (target / "2023/2023-07-15/A.NEF").read_text() == "2023/2023-07-15/A.NEF"
    out = capsys.readouterr().out
    assert "is inside target folder" in out
    assert "ORGANIZATION SUMMARY" not in out
    assert calls == []


def test_source_equal_to_target_is_refused(tmp_path, make_tree, tree_listing, fake_exif, capsys):
    make_tree(tmp_path, ["2023/2023-07-15/A.NEF"])
    calls = fake_exif()

    organize_raw_files(str(tmp_path), str(tmp_path))

    assert tree_listing(tmp_path) == ["2023/2023-07-15/A.NEF"]
    assert "is inside target folder" in capsys.readouterr().out
    assert calls == []


# DISC-5
def test_target_inside_source_is_not_reindexed(tmp_path, make_tree, tree_listing, fake_exif):
    make_tree(tmp_path, ["card/B.NEF", "RAW/2023/2023-07-15/A.NEF"])
    calls = fake_exif()

    organize_raw_files(str(tmp_path), str(tmp_path / "RAW"))

    assert tree_listing(tmp_path / "RAW") == ["2023/2023-07-15/A.NEF", "2023/2023-07-15/B.NEF"]
    assert (tmp_path / "RAW/2023/2023-07-15/A.NEF").read_text() == "RAW/2023/2023-07-15/A.NEF"
    assert [p for call in calls for p in call] == [str(tmp_path / "card/B.NEF")]


# CLI-13
def _run_cli(monkeypatch, *argv):
    called = {"organize": [], "eject": []}
    monkeypatch.setattr(cli, "organize_raw_files", lambda *a, **k: called["organize"].append(a) or _DONE)
    monkeypatch.setattr(cli, "eject_volume", lambda *a: called["eject"].append(a))
    monkeypatch.setattr(sys, "argv", ["nef", *argv])
    cli.main()
    return called


def test_cli_refuses_source_inside_target(tmp_path, monkeypatch, capsys):
    src = tmp_path / "RAW" / "2023"
    src.mkdir(parents=True)

    with pytest.raises(SystemExit) as exc:
        _run_cli(monkeypatch, "-e", str(src), str(tmp_path / "RAW"))

    assert exc.value.code == 1
    out = capsys.readouterr().out
    assert f"Error: Source folder '{src.resolve()}' is inside target folder '{(tmp_path / 'RAW').resolve()}'." in out


def test_cli_allows_target_inside_source(tmp_path, monkeypatch):
    called = _run_cli(monkeypatch, str(tmp_path), str(tmp_path / "RAW"))
    assert len(called["organize"]) == 1


# Review follow-ups: identity, not spelling (case-insensitive APFS)
def _case_insensitive(tmp_path):
    probe = tmp_path / "CaseProbe"
    probe.mkdir()
    return (tmp_path / "caseprobe").exists()


def test_same_folder_different_case_is_refused(tmp_path, make_tree, tree_listing, fake_exif, capsys):
    if not _case_insensitive(tmp_path):
        pytest.skip("case-sensitive filesystem")
    make_tree(tmp_path / "RAW", ["2023/2023-07-15/DSC_0001.NEF", "2023/2023-07-16/DSC_0001.NEF"])
    calls = fake_exif()

    result = organize_raw_files(str(tmp_path / "raw"), str(tmp_path / "RAW"))

    assert result.refused and calls == []
    assert "is inside target folder" in capsys.readouterr().out


def test_target_inside_source_different_case_not_reindexed(tmp_path, make_tree, fake_exif):
    if not _case_insensitive(tmp_path):
        pytest.skip("case-sensitive filesystem")
    make_tree(tmp_path, ["card/B.NEF", "RAW/2023/2023-07-15/A.NEF"])
    calls = fake_exif()

    organize_raw_files(str(tmp_path), str(tmp_path / "raw"))

    assert [p for call in calls for p in call] == [str(tmp_path / "card/B.NEF")]


def test_cli_refusal_calls_nothing(tmp_path, monkeypatch):
    src = tmp_path / "RAW" / "2023"
    src.mkdir(parents=True)
    called = []
    monkeypatch.setattr(cli, "organize_raw_files", lambda *a, **k: called.append("organize"))
    monkeypatch.setattr(cli, "eject_volume", lambda *a: called.append("eject"))
    monkeypatch.setattr(sys, "argv", ["nef", "-e", str(src), str(tmp_path / "RAW")])

    with pytest.raises(SystemExit):
        cli.main()

    assert called == []
