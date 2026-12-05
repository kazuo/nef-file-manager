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


def test_installed_metadata_used_without_checkout(monkeypatch, tmp_path):
    monkeypatch.setattr(_version, "_installed_version", lambda: "9.9.9")
    monkeypatch.setattr(_version, "PYPROJECT", tmp_path / "missing.toml")
    assert _version.read_version() == "9.9.9"


def test_unknown_when_nothing_available(monkeypatch, tmp_path):
    monkeypatch.setattr(_version, "_installed_version", lambda: None)
    monkeypatch.setattr(_version, "PYPROJECT", tmp_path / "missing.toml")
    assert _version.read_version() == "0+unknown"


def test_source_checkout_beats_stale_install(monkeypatch):
    """A stale installed copy elsewhere on sys.path must not override the checkout being run."""
    monkeypatch.setattr(_version, "_installed_version", lambda: "0.0.1")
    assert _version.read_version() == _pyproject_version()


def test_unrelated_pyproject_is_ignored(monkeypatch, tmp_path):
    other = tmp_path / "pyproject.toml"
    other.write_text('[project]\nname = "other"\nversion = "7.7.7"\n')
    monkeypatch.setattr(_version, "PYPROJECT", other)
    monkeypatch.setattr(_version, "_installed_version", lambda: "1.2.3")
    assert _version.read_version() == "1.2.3"
