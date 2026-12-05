"""Shared fixtures. See docs/specs/testing.md."""
from pathlib import Path

import pytest

from nef_file_manager import core, metadata


def _make_tree(root: Path, paths: list[str]) -> Path:
    """Create files under root; each file's content is its relative path."""
    for rel in paths:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(rel)
    return root


def _tree_listing(root: Path) -> list[str]:
    return sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())


@pytest.fixture
def make_tree():
    return _make_tree


@pytest.fixture
def tree_listing():
    return _tree_listing


@pytest.fixture
def fake_exif(monkeypatch):
    """Replace get_batch_exif. Call with date_by_stem / default; returns the list of calls."""
    calls: list[list[str]] = []

    def install(date_by_stem=None, default="2023:07:15 10:00:00", date_by_content=None):
        """date_by_content maps a file's text (make_tree writes the original relative
        path) to a date, so a file keeps its date after being moved or renamed."""
        date_by_stem = date_by_stem or {}
        date_by_content = date_by_content or {}

        def fake(paths):
            calls.append(list(paths))
            out = {}
            for p in paths:
                try:
                    content = Path(p).read_text()
                except (OSError, UnicodeDecodeError):
                    content = None
                if content in date_by_content:
                    date = date_by_content[content]
                else:
                    date = date_by_stem.get(Path(p).stem, default)
                if date is None:
                    continue
                out[p] = {"SourceFile": p, "CreateDate": date} if date else {"SourceFile": p}
            return out

        monkeypatch.setattr(metadata, "get_batch_exif", fake)
        return calls

    return install


def _tree_bytes(root: Path) -> dict:
    """{relative path: bytes} for every file, for byte-identical comparisons."""
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


@pytest.fixture
def tree_bytes():
    return _tree_bytes


@pytest.fixture
def fixed_clock(monkeypatch):
    """Freeze time.time in core so phase durations print as 0.00s."""
    monkeypatch.setattr(core.time, "time", lambda: 1_000_000.0)


@pytest.fixture
def run_cli(monkeypatch):
    """Run main() with argv; organize/eject are stubbed and recorded in order.

    Returns (calls, exit_code). calls is a list of ("organize", src, tgt, copy_only)
    and ("eject", path) tuples. exit_code is None when main() returned normally.
    """
    import sys
    from types import SimpleNamespace

    from nef_file_manager import __main__ as cli

    def _run(*argv, result=None):
        calls = []
        done = result or SimpleNamespace(complete=True, files_not_imported=0)
        monkeypatch.setattr(cli, "organize_raw_files",
                            lambda s, t, copy_only=False: calls.append(("organize", s, t, copy_only)) or done)
        monkeypatch.setattr(cli, "eject_volume", lambda p: calls.append(("eject", p)))
        monkeypatch.setattr(sys, "argv", ["nef_file_manager", *map(str, argv)])
        try:
            cli.main()
        except SystemExit as e:
            return calls, e.code
        return calls, None

    return _run


# Smallest valid JPEG; exiftool can write a CreateDate into it.
TINY_JPEG = bytes.fromhex(
    "ffd8ffe000104a46494600010101004800480000ffdb004300" + "ff" * 64 +
    "ffc0000b080001000101011100ffc4001410010000000000000000000000000000000000ffda0008010100003f10ffd9")


@pytest.fixture
def dated_jpeg():
    """Write a real JPEG at path with the given CreateDate (needs exiftool)."""
    import shutil
    import subprocess

    if shutil.which("exiftool") is None:
        pytest.skip("exiftool not installed")

    def _make(path: Path, create_date: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(TINY_JPEG)
        subprocess.run(["exiftool", "-q", "-overwrite_original", f"-CreateDate={create_date}", str(path)], check=True)
        return path

    return _make
