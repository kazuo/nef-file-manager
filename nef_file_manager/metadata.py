"""Capture dates: one batch exiftool call per run, mtime for NEV (META, DATE)."""
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path

from . import media
from typing import Dict, List, Optional


def file_modify_date(path: Path) -> dict:
    """Metadata entry built from the file's modified time (camera local time on the card)."""
    mtime = datetime.fromtimestamp(path.stat().st_mtime)
    return {"SourceFile": str(path), "FileModifyDate": mtime.strftime('%Y:%m:%d %H:%M:%S')}


def get_batch_exif(file_paths: List[str]) -> Dict[str, dict]:
    """Calls exiftool once for a list of files and returns a mapping of path to metadata.

    Paths are passed on stdin (-@ -), so there is no command-line length limit.
    exiftool exits non-zero when any single file fails but still reports the rest;
    those results are kept and its per-file errors are printed. Only a missing
    exiftool or unusable output is a total failure ({}).
    """
    # Send absolute paths: in an -@ file a line starting with '#' is a comment,
    # leading spaces are trimmed and '-' starts an option, which only a relative
    # path can begin with. Relative paths are joined to the cwd *without*
    # normalising ('..' must go through symlinks as the OS would), and every
    # caller string gets the result, even when two of them name the same file.
    sent_to_original: Dict[str, List[str]] = {}
    for p in file_paths:
        if "\n" in p:
            print(f"Cannot read metadata for a path containing a newline: {p!r}")
        else:
            sent = p if os.path.isabs(p) else os.path.join(os.getcwd(), p)
            sent_to_original.setdefault(sent, []).append(p)
    if not sent_to_original:
        return {}

    try:
        result = subprocess.run(
            ['exiftool', '-j', '-CreateDate', '-DateTimeOriginal', '-ModifyDate', '-@', '-'],
            input="".join(f"{p}\n" for p in sent_to_original),
            capture_output=True,
            encoding="utf-8",
        )
        # exiftool reports a file it could not read as "Error: <reason> - <path>"
        per_file_failures = any(
            line.startswith("Error") and any(line.endswith(f" - {sent}") for sent in sent_to_original)
            for line in result.stderr.splitlines()
        )
        if result.returncode != 0 or per_file_failures:
            for line in result.stderr.splitlines():
                if line.startswith(("Error", "Warning")):
                    print(f"exiftool: {line}")
        if not result.stdout.strip() and per_file_failures:
            return {}  # every file failed individually; already reported above
        try:
            batch_data = json.loads(result.stdout)
        except json.JSONDecodeError:
            detail = result.stderr.strip() or f"exit code {result.returncode}, no JSON output"
            raise RuntimeError(detail)
        results: Dict[str, dict] = {}
        for item in batch_data:
            if 'SourceFile' in item:
                for original in sent_to_original.get(item['SourceFile'], [item['SourceFile']]):
                    results[original] = item
        return results
    except Exception as e:
        print(f"Error during batch metadata extraction: {e}")
        return {}


def get_image_datetime(image_exif: dict) -> Optional[datetime]:
    for field in ['CreateDate', 'DateTimeOriginal', 'ModifyDate', 'FileModifyDate']:
        if field in image_exif:
            val = image_exif[field]
            try:
                date_str = val[0] if isinstance(val, list) else val
                return datetime.strptime(date_str[:19], '%Y:%m:%d %H:%M:%S')
            except (ValueError, TypeError, IndexError):
                continue
    return None


def read_run_metadata(primary_paths: List[str]) -> Dict[str, dict]:
    """Metadata for every primary of a run: one exiftool call for all of them, except
    NEV clips, which exiftool can't read and which are dated by file mtime (META-6)."""
    exif_paths = [p for p in primary_paths if Path(p).suffix.lower() not in media.MTIME_DATED_EXTENSIONS]
    metadata_lookup = get_batch_exif(exif_paths)
    for p in primary_paths:
        if Path(p).suffix.lower() in media.MTIME_DATED_EXTENSIONS:
            print(f"Using file modified time for {Path(p).name}")
            try:
                metadata_lookup[p] = file_modify_date(Path(p))
            except OSError as e:
                print(f"Could not read modified time of {p}: {e}")
    return metadata_lookup
