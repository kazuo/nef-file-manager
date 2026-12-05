"""Baseline suite: safety (safety.md) and environment / non-functional (overview.md)."""
import ast
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

from nef_file_manager import core, metadata, transfer
from nef_file_manager.core import organize_raw_files

ROOT = Path(__file__).parents[1]
needs_rsync = pytest.mark.skipif(shutil.which("rsync") is None, reason="rsync not installed")
CARD = ["DCIM/100NZ6_3/DSC_0001.NEF", "DCIM/100NZ6_3/DSC_0001.JPG", "DCIM/100NZ6_3/DSC_0002.MP4",
        "DCIM/101NZ6_3/DSC_0001.NEF", "_Rejected/DSC_0009.NEF", "notes.txt"]


# SAFE-1
@needs_rsync
def test_copy_mode_leaves_source_byte_identical(tmp_path, make_tree, tree_bytes, fake_exif):
    card = make_tree(tmp_path / "card", CARD)
    before = tree_bytes(card)
    fake_exif()

    organize_raw_files(str(card), str(tmp_path / "out"), copy_only=True)

    assert tree_bytes(card) == before


# SAFE-2
def test_one_failure_does_not_stop_or_undo_others(tmp_path, make_tree, tree_listing, fake_exif, monkeypatch):
    card = make_tree(tmp_path / "card", ["A.NEF", "B.NEF", "C.NEF"])
    fake_exif()
    real_move = shutil.move

    def flaky(s, d):
        if Path(s).name == "B.NEF":
            raise OSError("I/O error")
        return real_move(s, d)
    monkeypatch.setattr(transfer.shutil, "move", flaky)

    organize_raw_files(str(card), str(tmp_path / "out"))

    assert tree_listing(tmp_path / "out") == ["2023/2023-07-15/A.NEF", "2023/2023-07-15/C.NEF"]
    assert tree_listing(card) == ["B.NEF"]


# SAFE-3
@needs_rsync
@pytest.mark.parametrize("copy_only", [False, True])
def test_rejected_never_touched(tmp_path, make_tree, tree_bytes, fake_exif, copy_only):
    card = make_tree(tmp_path / "card", CARD)
    before = {k: v for k, v in tree_bytes(card).items() if k.startswith("_Rejected")}
    fake_exif()

    organize_raw_files(str(card), str(tmp_path / "out"), copy_only=copy_only)

    assert {k: v for k, v in tree_bytes(card).items() if k.startswith("_Rejected")} == before


# ENV-1
def test_requires_python_313():
    meta = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert meta["project"]["requires-python"] == ">=3.13"


# ENV-5
@pytest.mark.integration
@pytest.mark.skipif(shutil.which("uv") is None, reason="uv not installed")
def test_run_sh_help():
    result = subprocess.run(["./run.sh", "--help"], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0
    assert "--source" in result.stdout


# NFR-1
def test_one_exiftool_process_per_run(tmp_path, make_tree, monkeypatch):
    card = make_tree(tmp_path / "card", [f"DSC_{i:04d}.NEF" for i in range(50)])
    exiftool_calls = []

    def run(cmd, input="", **kwargs):
        exiftool_calls.append(cmd)
        paths = [p for p in input.splitlines() if p]
        out = [{"SourceFile": p, "CreateDate": "2023:07:15 10:00:00"} for p in paths]
        return SimpleNamespace(stdout=json.dumps(out), stderr="", returncode=0)
    monkeypatch.setattr(metadata.subprocess, "run", run)

    result = organize_raw_files(str(card), str(tmp_path / "out"))

    assert len(exiftool_calls) == 1 and exiftool_calls[0][0] == "exiftool"
    assert result.files_transferred == 50


# NFR-3
def test_runtime_imports_are_stdlib_only():
    for name in ["core.py", "__main__.py", "__init__.py", "_version.py"]:
        tree = ast.parse((ROOT / "nef_file_manager" / name).read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                mods = [node.module]
            else:
                continue
            for mod in mods:
                assert mod.split(".")[0] in sys.stdlib_module_names, f"{name}: {mod}"
