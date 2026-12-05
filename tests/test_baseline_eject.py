"""Baseline suite: eject (docs/specs/system/eject.md). Never runs a real diskutil."""
from types import SimpleNamespace

import pytest

from nef_file_manager import core, volume
from nef_file_manager.core import eject_volume, get_mount_point


@pytest.fixture
def no_diskutil(monkeypatch):
    calls = []

    def run(cmd, **kwargs):
        calls.append(cmd)
        return SimpleNamespace(returncode=1, stderr="Unmount of disk4 failed: busy\n", stdout="")
    monkeypatch.setattr(volume.subprocess, "run", run)
    return calls


def _mounts(monkeypatch, *mount_points):
    monkeypatch.setattr(volume.os.path, "ismount", lambda p: p in mount_points)


# EJ-1
def test_path_itself_is_a_mount_point(monkeypatch):
    _mounts(monkeypatch, "/Volumes/NIKON Z 6_3")
    monkeypatch.setattr(volume.Path, "resolve", lambda self: self)
    assert get_mount_point("/Volumes/NIKON Z 6_3") == "/Volumes/NIKON Z 6_3"


def test_no_mount_point_at_all(monkeypatch):
    _mounts(monkeypatch)                       # nothing is a mount, not even /
    monkeypatch.setattr(volume.Path, "resolve", lambda self: self)
    assert get_mount_point("/Volumes/NIKON/DCIM/100NZ6_3") is None


# EJ-2
def test_no_mount_point_does_nothing(monkeypatch, no_diskutil, capsys):
    monkeypatch.setattr(volume, "get_mount_point", lambda p: None)
    eject_volume("/somewhere")
    assert "Could not find mount point for /somewhere" in capsys.readouterr().out
    assert no_diskutil == []


# EJ-3
@pytest.mark.parametrize("mp", ["/", "/System/Volumes/Data"])
def test_internal_volume_is_not_ejected(monkeypatch, no_diskutil, capsys, mp):
    monkeypatch.setattr(volume, "get_mount_point", lambda p: mp)
    eject_volume("/Users/x/Pictures")
    assert f"is not on an external volume (Mount point: {mp})" in capsys.readouterr().out
    assert no_diskutil == []


# EJ-4
def test_eject_failure_is_reported_not_raised(monkeypatch, no_diskutil, capsys):
    monkeypatch.setattr(volume, "get_mount_point", lambda p: "/Volumes/NIKON")
    eject_volume("/Volumes/NIKON/DCIM")
    out = capsys.readouterr().out
    assert no_diskutil == [["diskutil", "eject", "/Volumes/NIKON"]]
    assert "Ejecting volume: /Volumes/NIKON" in out
    assert "Failed to eject volume: Unmount of disk4 failed: busy" in out


def test_eject_success_message(monkeypatch, capsys):
    monkeypatch.setattr(volume, "get_mount_point", lambda p: "/Volumes/NIKON")
    monkeypatch.setattr(volume.subprocess, "run", lambda cmd, **k: SimpleNamespace(returncode=0, stderr="", stdout=""))
    eject_volume("/Volumes/NIKON")
    assert "Volume ejected successfully." in capsys.readouterr().out
