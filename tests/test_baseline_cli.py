"""Baseline suite: CLI (docs/specs/system/cli.md, NFR-2)."""
import re

import pytest

from nef_file_manager import __main__ as cli


@pytest.fixture
def dirs(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "tgt").mkdir()
    return tmp_path / "src", tmp_path / "tgt"


# CLI-1
@pytest.mark.parametrize("form", ["positional", "short", "long"])
def test_all_argument_forms_reach_organize(run_cli, dirs, form):
    src, tgt = dirs
    argv = {
        "positional": [src, tgt],
        "short": ["-s", src, "-t", tgt],
        "long": ["--source", src, "--target", tgt],
    }[form]

    calls, code = run_cli(*argv)

    assert code is None
    assert calls == [("organize", str(src.resolve()), str(tgt.resolve()), False)]


# CLI-3
def test_no_args_uses_defaults(run_cli, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli.Path, "home", lambda: tmp_path)
    default_src = tmp_path / "Pictures" / "Nikon Transfer 2"
    default_src.mkdir(parents=True)

    calls, code = run_cli()

    assert code is None
    assert calls == [("organize", str(default_src.resolve()), str((tmp_path / "Pictures" / "RAW").resolve()), False)]
    out = capsys.readouterr().out
    assert f"Using default source folder: {default_src}" in out
    assert f"Using default target folder: {tmp_path / 'Pictures' / 'RAW'}" in out


# CLI-4: ~ expansion (whitespace preservation is in test_cli.py)
def test_tilde_is_expanded(run_cli, tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "card").mkdir()

    calls, code = run_cli("~/card", "~/lib")

    assert code is None
    assert calls[0][1:3] == (str((tmp_path / "card").resolve()), str((tmp_path / "lib").resolve()))


# CLI-6 (replaces the mock-heavy test_main_source_not_found_with_repr)
def test_missing_source_exits_1_and_touches_nothing(run_cli, tmp_path, capsys):
    missing, tgt = tmp_path / "no card", tmp_path / "new" / "lib"

    calls, code = run_cli(missing, tgt)

    assert code == 1
    assert calls == []
    assert not tgt.exists()
    assert f"Error: Source folder {str(missing)!r} does not exist." in capsys.readouterr().out


# CLI-7
def test_missing_target_is_created_with_parents(run_cli, dirs, tmp_path, capsys):
    src, _ = dirs
    tgt = tmp_path / "a" / "b" / "lib"

    calls, code = run_cli(src, tgt)

    assert code is None and tgt.is_dir()
    assert f"Target folder '{tgt}' does not exist. Creating it..." in capsys.readouterr().out


# CLI-8
def test_symlinks_are_resolved_and_printed(run_cli, dirs, tmp_path, capsys):
    src, tgt = dirs
    (tmp_path / "src-link").symlink_to(src)
    (tmp_path / "tgt-link").symlink_to(tgt)

    calls, _ = run_cli(tmp_path / "src-link", tmp_path / "tgt-link")

    assert calls[0][1:3] == (str(src.resolve()), str(tgt.resolve()))
    out = capsys.readouterr().out
    assert f"Source: {src.resolve()}" in out and f"Target: {tgt.resolve()}" in out


# CLI-9
@pytest.mark.parametrize("flag, expected", [(None, False), ("-c", True), ("--copy", True)])
def test_copy_flag(run_cli, dirs, flag, expected):
    src, tgt = dirs
    calls, _ = run_cli(*([flag] if flag else []), src, tgt)
    assert calls[0][3] is expected


# CLI-10
@pytest.mark.parametrize("copy", [False, True])
def test_eject_runs_after_organize(run_cli, dirs, copy):
    src, tgt = dirs
    calls, code = run_cli("-e", *(["-c"] if copy else []), src, tgt)

    assert code is None
    assert [c[0] for c in calls] == ["organize", "eject"]
    assert calls[1] == ("eject", str(src.resolve()))


def test_no_eject_without_flag(run_cli, dirs):
    calls, _ = run_cli(*dirs)
    assert [c[0] for c in calls] == ["organize"]


def test_eject_when_nothing_to_do(run_cli, dirs):
    """An empty card is a complete run (OUT-4), so it is still ejected."""
    calls, code = run_cli("--eject", *dirs)
    assert code is None and calls[-1][0] == "eject"


# CLI-help / NFR-2
def _help(capsys, monkeypatch):
    import sys
    monkeypatch.setattr(sys, "argv", ["nef_file_manager", "--help"])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    return exc.value.code, capsys.readouterr().out


def test_help_exits_0_and_lists_options(capsys, monkeypatch):
    code, out = _help(capsys, monkeypatch)
    assert code == 0
    for opt in ["--source", "--target", "--copy", "--eject"]:
        assert opt in out


def test_no_undocumented_flags(capsys, monkeypatch):
    """NFR-2: only the flags in CLI-1, CLI-9 and CLI-10 (plus --help)."""
    _, out = _help(capsys, monkeypatch)
    flags = set(re.findall(r"(?<![\w-])(--?[a-z][\w-]*)", out.split("Examples:")[0]))
    assert flags == {"-h", "--help", "-s", "--source", "-t", "--target", "-c", "--copy", "-e", "--eject"}
