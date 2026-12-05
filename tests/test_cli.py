import pytest
from types import SimpleNamespace
import sys
from unittest.mock import patch, MagicMock
from pathlib import Path
from nef_file_manager.__main__ import main

def test_main_source_not_found_with_repr():
    """Test that the error message uses repr() and exits when source is not found."""
    with patch("sys.argv", ["nef_file_manager", "/non/existent/path"]), \
         patch("sys.exit") as mock_exit, \
         patch("builtins.print") as mock_print:
        
        main()
        
        # Verify that print was called with the repr of the path
        any_call_with_error = any("Error: Source folder '/non/existent/path'" in str(call) for call in mock_print.call_args_list)
        assert any_call_with_error
        mock_exit.assert_called_with(1)

def _run_main(monkeypatch, *argv):
    calls = []
    monkeypatch.setattr("nef_file_manager.__main__.organize_raw_files", lambda *a, **k: calls.append(a) or SimpleNamespace(complete=True, files_not_imported=0))
    monkeypatch.setattr(sys, "argv", ["nef_file_manager", *argv])
    main()
    return calls


def test_main_source_with_trailing_space_fallback(tmp_path, monkeypatch):
    """CLI-5: /Volumes/NIKON falls back to a real folder named 'NIKON ' (trailing space)."""
    (tmp_path / "NIKON ").mkdir()

    calls = _run_main(monkeypatch, str(tmp_path / "NIKON"), str(tmp_path / "target"))

    assert len(calls) == 1
    assert calls[0][0] == str((tmp_path / "NIKON ").resolve())


def test_main_source_without_strip(tmp_path, monkeypatch):
    """CLI-4: leading/trailing spaces in the source path are preserved."""
    spaced = tmp_path / "  spaced  "
    spaced.mkdir()

    calls = _run_main(monkeypatch, str(spaced), str(tmp_path / "target"))

    assert len(calls) == 1
    assert calls[0][0] == str(spaced.resolve())
    assert calls[0][0].endswith("  spaced  ")
