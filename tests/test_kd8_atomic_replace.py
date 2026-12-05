"""KD-8: an existing destination must survive a failed transfer.
Spec: docs/specs/changes/2026-12-04-kd-8-atomic-replace/delta.md
"""
import shutil
import subprocess
from pathlib import Path

import pytest

from nef_file_manager import core
from nef_file_manager.core import TransferOutcome, transfer_single_file

needs_rsync = pytest.mark.skipif(shutil.which("rsync") is None, reason="rsync not installed")


@pytest.fixture
def setup(tmp_path):
    src_dir, dest_dir = tmp_path / "src", tmp_path / "dest"
    src_dir.mkdir()
    dest_dir.mkdir()
    src = src_dir / "A.NEF"
    src.write_text("new")
    dest = dest_dir / "A.NEF"
    dest.write_text("old")
    return src, dest


def _partial_then_fail(cmd, **kwargs):
    """Simulate rsync writing part of its target, then failing (e.g. disk full)."""
    Path(cmd[-1]).write_text("ne")
    raise subprocess.CalledProcessError(23, cmd)


# XFER-11
def test_copy_failure_keeps_existing_dest(setup, monkeypatch):
    src, dest = setup
    monkeypatch.setattr(core.subprocess, "run", _partial_then_fail)

    assert transfer_single_file(src, str(dest.parent), copy_only=True) is TransferOutcome.FAILED

    assert dest.read_text() == "old"
    assert src.read_text() == "new"
    assert sorted(p.name for p in dest.parent.iterdir()) == ["A.NEF"]  # no temp left behind


def test_move_failure_keeps_existing_dest(setup, monkeypatch):
    src, dest = setup

    def boom(s, d):
        Path(d).write_text("ne")
        raise OSError("disk full")

    monkeypatch.setattr(core.shutil, "move", boom)

    assert transfer_single_file(src, str(dest.parent), copy_only=False) is TransferOutcome.FAILED

    assert dest.read_text() == "old"
    assert src.read_text() == "new"
    assert sorted(p.name for p in dest.parent.iterdir()) == ["A.NEF"]


# XFER-6 still replaces on success
@needs_rsync
@pytest.mark.parametrize("copy_only", [False, True])
def test_success_replaces_existing_dest(setup, copy_only):
    src, dest = setup

    assert transfer_single_file(src, str(dest.parent), copy_only=copy_only) is TransferOutcome.TRANSFERRED

    assert dest.read_text() == "new"
    assert src.exists() == copy_only
    assert sorted(p.name for p in dest.parent.iterdir()) == ["A.NEF"]


@needs_rsync
@pytest.mark.parametrize("copy_only", [False, True])
def test_success_without_existing_dest(tmp_path, copy_only):
    src = tmp_path / "A.NEF"
    src.write_text("new")
    dest_dir = tmp_path / "dest"
    dest_dir.mkdir()

    assert transfer_single_file(src, str(dest_dir), copy_only=copy_only) is TransferOutcome.TRANSFERRED

    assert (dest_dir / "A.NEF").read_text() == "new"
    assert sorted(p.name for p in dest_dir.iterdir()) == ["A.NEF"]


@needs_rsync
@pytest.mark.skipif(not hasattr(__import__("os"), "chflags"), reason="needs BSD file flags")
@pytest.mark.parametrize("copy_only", [False, True])
def test_success_replaces_locked_dest(setup, copy_only):
    import os, stat
    src, dest = setup
    os.chflags(dest, stat.UF_IMMUTABLE)
    try:
        assert transfer_single_file(src, str(dest.parent), copy_only=copy_only) is TransferOutcome.TRANSFERRED
        assert dest.read_text() == "new"
    finally:
        os.chflags(dest, 0)
