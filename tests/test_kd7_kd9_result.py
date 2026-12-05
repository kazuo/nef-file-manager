"""KD-7: the run reports success/failure (result, exit code, eject). KD-9: dateless groups are reported.
Spec: docs/specs/system/cli.md (CLI-10, CLI-11), transfer.md (OUT-4, XFER-2)
"""
import shutil
import sys
from types import SimpleNamespace

import pytest

from nef_file_manager import __main__ as cli, transfer
from nef_file_manager import core
from nef_file_manager.core import TransferOutcome, organize_raw_files, transfer_single_file

pytestmark = pytest.mark.skipif(shutil.which("rsync") is None, reason="rsync not installed")


# XFER: three outcomes
def test_transfer_outcomes(tmp_path, monkeypatch):
    src = tmp_path / "A.NEF"
    src.write_text("x")
    dest = tmp_path / "out"
    dest.mkdir()

    assert transfer_single_file(src, str(dest), copy_only=True) is TransferOutcome.TRANSFERRED
    assert transfer_single_file(src, str(dest), copy_only=True) is TransferOutcome.SKIPPED   # already imported
    assert transfer_single_file(src, str(tmp_path)) is TransferOutcome.SKIPPED               # onto itself

    def boom(*a, **k):
        raise OSError("disk full")
    monkeypatch.setattr(transfer.shutil, "move", boom)
    (dest / "A.NEF").unlink()
    assert transfer_single_file(src, str(dest)) is TransferOutcome.FAILED


# OUT-4: complete run
def test_complete_run(tmp_path, make_tree, fake_exif, capsys):
    card = make_tree(tmp_path / "card", ["A.NEF", "A.JPG", "notes.txt"])
    fake_exif()

    result = organize_raw_files(str(card), str(tmp_path / "out"), copy_only=True)

    assert result.complete
    assert result.files_transferred == 2
    assert result.files_not_imported == 0
    assert "Result:                complete" in capsys.readouterr().out


def test_rerun_counts_already_present(tmp_path, make_tree, fake_exif, capsys):
    card = make_tree(tmp_path / "card", ["A.NEF"])
    fake_exif()
    organize_raw_files(str(card), str(tmp_path / "out"), copy_only=True)
    capsys.readouterr()

    result = organize_raw_files(str(card), str(tmp_path / "out"), copy_only=True)

    assert result.complete
    assert result.files_already_present == 1
    assert "Files already present: 1" in capsys.readouterr().out


@pytest.mark.parametrize("paths", [[], ["notes.txt"]])
def test_nothing_to_do_is_complete(tmp_path, make_tree, fake_exif, paths):
    card = make_tree(tmp_path / "card", paths)
    card.mkdir(exist_ok=True)
    fake_exif()

    assert organize_raw_files(str(card), str(tmp_path / "out")).complete


def test_failed_transfer_makes_run_incomplete(tmp_path, make_tree, fake_exif, monkeypatch, capsys):
    card = make_tree(tmp_path / "card", ["A.NEF", "B.NEF"])
    fake_exif()
    real_move = shutil.move

    def flaky(s, d):
        if str(s).endswith("B.NEF"):
            raise OSError("I/O error")
        return real_move(s, d)
    monkeypatch.setattr(transfer.shutil, "move", flaky)

    result = organize_raw_files(str(card), str(tmp_path / "out"))

    assert not result.complete
    assert result.files_failed == [card / "B.NEF"]
    assert result.files_not_imported == 1
    out = capsys.readouterr().out
    assert "Files failed:          1" in out
    assert "Result:                INCOMPLETE (1 file(s) not imported)" in out


def test_missing_metadata_makes_run_incomplete(tmp_path, make_tree, fake_exif):
    card = make_tree(tmp_path / "card", ["A.NEF", "A.JPG", "B.NEF"])
    fake_exif({"A": None})

    result = organize_raw_files(str(card), str(tmp_path / "out"))

    assert not result.complete
    assert result.groups_no_metadata == [card / "A.NEF"]
    assert result.files_not_imported == 2


# KD-9 / XFER-2
def test_dateless_group_is_reported(tmp_path, make_tree, tree_listing, fake_exif, capsys):
    card = make_tree(tmp_path / "card", ["A.NEF", "A.xmp", "B.NEF"])
    fake_exif({"A": ""})

    result = organize_raw_files(str(card), str(tmp_path / "out"))

    assert tree_listing(card) == ["A.NEF", "A.xmp"]
    assert not result.complete
    assert result.groups_no_date == [card / "A.NEF"]
    assert result.files_not_imported == 2
    out = capsys.readouterr().out
    assert f"No capture date for {card / 'A.NEF'}, left in place" in out
    assert "Groups no date:        1" in out


def test_refused_run_is_not_complete(tmp_path, fake_exif):
    (tmp_path / "out" / "2023").mkdir(parents=True)
    fake_exif()

    result = organize_raw_files(str(tmp_path / "out" / "2023"), str(tmp_path / "out"))

    assert result.refused and not result.complete


# CLI-10 / CLI-11
def _run_cli(monkeypatch, tmp_path, result, *flags, ejected=None):
    ejected = [] if ejected is None else ejected
    monkeypatch.setattr(cli, "organize_raw_files", lambda *a, **k: result)
    monkeypatch.setattr(cli, "eject_volume", lambda p: ejected.append(p))
    (tmp_path / "card").mkdir(exist_ok=True)
    monkeypatch.setattr(sys, "argv", ["nef", *flags, str(tmp_path / "card"), str(tmp_path / "out")])
    cli.main()
    return ejected


def test_cli_incomplete_exits_1_and_does_not_eject(tmp_path, monkeypatch, capsys):
    result = SimpleNamespace(complete=False, files_not_imported=3)

    ejected = []
    with pytest.raises(SystemExit) as exc:
        _run_cli(monkeypatch, tmp_path, result, "-e", ejected=ejected)

    assert exc.value.code == 1
    assert ejected == []
    assert "Not ejecting: 3 file(s) were not imported." in capsys.readouterr().out


def test_cli_incomplete_without_eject_exits_1(tmp_path, monkeypatch):
    with pytest.raises(SystemExit) as exc:
        _run_cli(monkeypatch, tmp_path, SimpleNamespace(complete=False, files_not_imported=1))
    assert exc.value.code == 1


def test_cli_complete_ejects_and_exits_0(tmp_path, monkeypatch):
    ejected = _run_cli(monkeypatch, tmp_path, SimpleNamespace(complete=True, files_not_imported=0), "-e")
    assert ejected == [str((tmp_path / "card").resolve())]


# Review follow-ups: errors inside the run are reported, never raised (OUT-4)
def test_unwritable_target_is_reported_not_raised(tmp_path, make_tree, fake_exif, capsys):
    card = make_tree(tmp_path / "card", ["A.NEF", "A.JPG", "B.NEF"])
    out = tmp_path / "out"
    out.mkdir()
    out.chmod(0o555)
    fake_exif()
    try:
        result = organize_raw_files(str(card), str(out))
    finally:
        out.chmod(0o755)

    assert not result.complete
    assert result.files_not_imported == 3
    text = capsys.readouterr().out
    assert "Error processing" in text
    assert "Result:                INCOMPLETE (3 file(s) not imported)" in text


def test_vanished_nev_is_reported_not_raised(tmp_path, make_tree, fake_exif, capsys):
    card = make_tree(tmp_path / "card", ["A.NEF"])
    (card / "B.NEV").symlink_to(card / "missing.NEV")   # dangling: stat fails
    fake_exif()

    result = organize_raw_files(str(card), str(tmp_path / "out"))

    assert result.files_transferred == 1
    assert result.groups_no_metadata == [card / "B.NEV"]
    assert not result.complete


def test_transfer_that_raises_counts_as_failed(tmp_path, make_tree, fake_exif, monkeypatch):
    """Even if transfer_single_file breaks its 'never raises' contract, the file must count."""
    card = make_tree(tmp_path / "card", ["A.NEF", "A.JPG"])
    fake_exif()
    real = core.transfer_single_file

    def flaky(path, *a, **k):
        if path.suffix == ".JPG":
            raise RuntimeError("boom")
        return real(path, *a, **k)
    monkeypatch.setattr(transfer, "transfer_single_file", flaky)

    result = organize_raw_files(str(card), str(tmp_path / "out"))

    assert not result.complete
    assert result.files_failed == [card / "A.JPG"]
    assert result.files_not_imported == 1
