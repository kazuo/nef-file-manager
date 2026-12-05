"""KD-12: the trailing-space fallback never applies to the default source.
KD-13: an empty list date value falls through instead of raising.
Spec: docs/specs/system/cli.md (CLI-5), metadata.md (DATE-2), transfer.md (OUT-5)
"""
import sys
from datetime import datetime

import pytest

from nef_file_manager import __main__ as cli
from nef_file_manager.core import get_image_datetime


def test_missing_default_source_never_uses_a_space_folder(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli.Path, "home", lambda: tmp_path / "home")
    (tmp_path / " ").mkdir()                      # a folder literally named " " in the cwd
    monkeypatch.chdir(tmp_path)
    called = []
    monkeypatch.setattr(cli, "organize_raw_files", lambda *a, **k: called.append(a))
    monkeypatch.setattr(sys, "argv", ["nef"])

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 1
    assert called == []
    assert "Nikon Transfer 2' does not exist." in capsys.readouterr().out


def test_empty_list_falls_through():
    assert get_image_datetime({"CreateDate": [], "ModifyDate": "2023:01:01 00:00:00"}) == datetime(2023, 1, 1)
    assert get_image_datetime({"CreateDate": []}) is None
