"""KD-4: one source of truth for the version (pyproject.toml).
Spec: docs/specs/changes/2026-12-04-kd-4-version/delta.md
"""
import tomllib
from pathlib import Path

import nef_file_manager
from nef_file_manager import _version


def _pyproject_version():
    return tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text())["project"]["version"]


def test_version_matches_pyproject():
    assert nef_file_manager.__version__ == _pyproject_version()


def test_installed_metadata_wins(monkeypatch):
    monkeypatch.setattr(_version, "_installed_version", lambda: "9.9.9")
    assert _version.read_version() == "9.9.9"


def test_unknown_when_nothing_available(monkeypatch, tmp_path):
    monkeypatch.setattr(_version, "_installed_version", lambda: None)
    monkeypatch.setattr(_version, "PYPROJECT", tmp_path / "missing.toml")
    assert _version.read_version() == "0+unknown"
