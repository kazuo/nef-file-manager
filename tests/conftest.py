"""Shared fixtures. See docs/specs/testing.md."""
from pathlib import Path

import pytest

from nef_file_manager import core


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

        monkeypatch.setattr(core, "get_batch_exif", fake)
        return calls

    return install
