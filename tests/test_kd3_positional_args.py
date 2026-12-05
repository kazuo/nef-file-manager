"""KD-3: positional folders fill whichever roles the -s/-t flags left open.
Spec: docs/specs/changes/2026-12-04-kd-3-positional-args/delta.md
"""
import sys
from types import SimpleNamespace

import pytest

from nef_file_manager import __main__ as cli


@pytest.fixture
def run(tmp_path, monkeypatch):
    for d in ("A", "B", "C"):
        (tmp_path / d).mkdir()
    monkeypatch.setattr(cli.Path, "home", lambda: tmp_path / "home")

    def _run(*argv):
        calls = []
        monkeypatch.setattr(cli, "organize_raw_files",
                            lambda s, t, **k: calls.append((s, t)) or SimpleNamespace(complete=True, files_not_imported=0))
        monkeypatch.setattr(sys, "argv", ["nef", *[str(tmp_path / a) if a in ("A", "B", "C", "C/new") else a for a in argv]])
        cli.main()
        (src, tgt), = calls
        return src, tgt

    _run.p = lambda name: str((tmp_path / name).resolve())
    return _run


@pytest.mark.parametrize("argv", [
    ("A", "B"),
    ("-s", "A", "-t", "B"),
    ("--source", "A", "--target", "B"),
    ("-s", "A", "B"),      # KD-3: was source=B, target=default
    ("B", "-s", "A"),
    ("-t", "B", "A"),
    ("A", "-t", "B"),
])
def test_roles_are_filled(run, argv):
    assert run(*argv) == (run.p("A"), run.p("B"))


def test_only_source_flag_uses_default_target(run, capsys):
    (src, tgt) = run("-s", "A")
    assert src == run.p("A")
    assert tgt.endswith("home/Pictures/RAW")
    assert "Using default target folder" in capsys.readouterr().out


@pytest.mark.parametrize("argv", [
    ("-s", "A", "-t", "B", "C"),
    ("-s", "A", "B", "C"),
    ("-t", "B", "A", "C"),
])
def test_too_many_folders_is_an_error(run, argv, capsys, tmp_path, monkeypatch):
    organized = []
    monkeypatch.setattr(cli, "organize_raw_files", lambda *a, **k: organized.append(a))
    with pytest.raises(SystemExit) as exc:
        run(*[("C/new" if a == "C" else a) for a in argv])
    assert exc.value.code == 2
    assert "too many folders" in capsys.readouterr().err
    assert organized == []
    assert not (tmp_path / "C" / "new").exists()
    assert not (tmp_path / "home").exists()


def test_empty_flag_counts_as_not_given(run):
    assert run("-s", "", "A", "B") == (run.p("A"), run.p("B"))


def test_empty_positional_keeps_its_slot(run, capsys):
    """`nef "$SRC" "$TGT"` with SRC unset must not shift TGT into the source role."""
    with pytest.raises(SystemExit):           # default source doesn't exist under the fake home
        run("", "B")
    out = capsys.readouterr().out
    assert "Using default source folder" in out
    assert "Nikon Transfer 2' does not exist." in out


def test_empty_trailing_positional_means_default_target(run):
    src, tgt = run("A", "")
    assert src == run.p("A") and tgt.endswith("home/Pictures/RAW")
