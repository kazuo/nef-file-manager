"""META-5: one unreadable file must not discard the whole batch. KD-6: no argv-length limit.
Spec: docs/specs/changes/2026-12-04-meta-5-kd-6-exiftool/delta.md
"""
import json
import shutil
import subprocess
from types import SimpleNamespace

import pytest

from nef_file_manager import core, metadata
from nef_file_manager.core import get_batch_exif

def needs_exiftool(test):
    """Real exiftool: integration layer, skipped when it isn't installed."""
    return pytest.mark.integration(
        pytest.mark.skipif(shutil.which("exiftool") is None, reason="exiftool not installed")(test))
# Smallest valid JPEG; exiftool can write a CreateDate into it.
TINY_JPEG = bytes.fromhex(
    "ffd8ffe000104a46494600010101004800480000ffdb004300" + "ff" * 64 +
    "ffc0000b080001000101011100ffc4001410010000000000000000000000000000000000ffda0008010100003f10ffd9")


def _fake_run(stdout, returncode=0, stderr=""):
    calls = []

    def run(cmd, **kwargs):
        calls.append((cmd, kwargs))
        return SimpleNamespace(stdout=stdout, stderr=stderr, returncode=returncode)
    return run, calls


# META-1 / KD-6: paths go through stdin, not argv
def test_paths_are_passed_on_stdin(monkeypatch):
    run, calls = _fake_run(json.dumps([{"SourceFile": "/a b/x.NEF", "CreateDate": "2023:07:15 10:00:00"}]))
    monkeypatch.setattr(metadata.subprocess, "run", run)

    result = get_batch_exif(["/a b/x.NEF", "/c/y.JPG"])

    (cmd, kwargs), = calls
    assert cmd == ["exiftool", "-j", "-CreateDate", "-DateTimeOriginal", "-ModifyDate", "-@", "-"]
    assert kwargs["input"] == "/a b/x.NEF\n/c/y.JPG\n"
    assert kwargs["encoding"] == "utf-8"
    assert list(result) == ["/a b/x.NEF"]


# META-5
def test_partial_failure_keeps_good_results(monkeypatch, capsys):
    stdout = json.dumps([{"SourceFile": "/x.NEF", "CreateDate": "2023:07:15 10:00:00"}, {"SourceFile": "/._y.NEF"}])
    run, _ = _fake_run(stdout, returncode=1, stderr="Error: File format error - /._y.NEF\n    1 files could not be read\n")
    monkeypatch.setattr(metadata.subprocess, "run", run)

    result = get_batch_exif(["/x.NEF", "/._y.NEF", "/gone.NEF"])

    assert set(result) == {"/x.NEF", "/._y.NEF"}
    out = capsys.readouterr().out
    assert "exiftool: Error: File format error - /._y.NEF" in out
    assert "Error during batch metadata extraction" not in out


@pytest.mark.parametrize("stdout", ["", "not json"])
def test_no_usable_output_is_total_failure(monkeypatch, capsys, stdout):
    run, _ = _fake_run(stdout, returncode=1, stderr="Error: something\n")
    monkeypatch.setattr(metadata.subprocess, "run", run)

    assert get_batch_exif(["/x.NEF"]) == {}
    assert "Error during batch metadata extraction" in capsys.readouterr().out


def test_exiftool_missing(monkeypatch, capsys):
    def run(*a, **k):
        raise FileNotFoundError("exiftool")
    monkeypatch.setattr(metadata.subprocess, "run", run)

    assert get_batch_exif(["/x.NEF"]) == {}
    assert "Error during batch metadata extraction" in capsys.readouterr().out


def test_path_with_newline_is_not_sent(monkeypatch, capsys):
    run, calls = _fake_run("[]")
    monkeypatch.setattr(metadata.subprocess, "run", run)

    get_batch_exif(["/ok.NEF", "/bad\nname.NEF"])

    assert calls[0][1]["input"] == "/ok.NEF\n"
    assert "Cannot read metadata for a path containing a newline" in capsys.readouterr().out


# Integration: real exiftool
@needs_exiftool
def test_real_exiftool_bad_and_huge_batch(tmp_path):
    good = tmp_path / "ünï cødé" / "A.JPG"
    good.parent.mkdir()
    good.write_bytes(TINY_JPEG)
    subprocess.run(["exiftool", "-q", "-overwrite_original", "-CreateDate=2023:07:15 10:00:00", str(good)], check=True)
    junk = tmp_path / "._A.NEF"
    junk.write_bytes(b"\x00\x05\x16\x07\x00\x02\x00\x00Mac OS X        ")
    # ~1.3 MB of paths: more than macOS ARG_MAX (1 MB) would allow on a command line
    missing = [str(tmp_path / ("m" * 200) / f"{i:05d}.NEF") for i in range(6000)]

    result = get_batch_exif([str(good), str(junk), *missing])

    assert result[str(good)]["CreateDate"] == "2023:07:15 10:00:00"
    assert str(junk) in result and "CreateDate" not in result[str(junk)]
    assert not any(m in result for m in missing)


# Review follow-ups
@needs_exiftool
def test_relative_paths_with_special_leading_chars(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    names = [" lead.JPG", "#hash.JPG", "-ver.JPG", "plain.JPG"]
    for n in names:
        (tmp_path / n).write_bytes(TINY_JPEG)
    subprocess.run(["exiftool", "-q", "-overwrite_original", "-CreateDate=2023:07:15 10:00:00", "--", *names],
                   check=True, cwd=tmp_path)

    result = get_batch_exif(names)

    assert set(result) == set(names)  # keyed by the caller's own strings
    assert all(result[n]["CreateDate"] == "2023:07:15 10:00:00" for n in names)


@needs_exiftool
def test_every_file_failing_is_reported_per_file(tmp_path, capsys):
    result = get_batch_exif([str(tmp_path / "gone.NEF")])

    assert result == {}
    out = capsys.readouterr().out
    assert "exiftool: Error: File not found" in out
    assert "Error during batch metadata extraction" not in out


# Re-review follow-ups
@needs_exiftool
def test_missing_file_with_dash_in_name_is_per_file(tmp_path, capsys):
    assert get_batch_exif([str(tmp_path / "no - such.NEF")]) == {}
    out = capsys.readouterr().out
    assert "exiftool: Error: File not found" in out
    assert "Error during batch metadata extraction" not in out


@needs_exiftool
def test_relative_path_through_symlink_and_duplicates(tmp_path, monkeypatch):
    (tmp_path / "d" / "sub").mkdir(parents=True)
    img = tmp_path / "d" / "A.JPG"
    img.write_bytes(TINY_JPEG)
    subprocess.run(["exiftool", "-q", "-overwrite_original", "-CreateDate=2023:07:15 10:00:00", str(img)], check=True)
    (tmp_path / "link").symlink_to(tmp_path / "d" / "sub")
    monkeypatch.chdir(tmp_path)

    result = get_batch_exif(["link/../A.JPG", "d/A.JPG", "d/sub/../A.JPG"])

    assert set(result) == {"link/../A.JPG", "d/A.JPG", "d/sub/../A.JPG"}
