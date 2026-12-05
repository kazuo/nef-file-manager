"""Destination layout and naming: date folders and conflict-free group stems (DEST, XFER-12/13)."""
import filecmp
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import media, metadata


def create_folder(image_exif: dict, base_folder: str) -> Tuple[Optional[str], bool]:
    image_dt: Optional[datetime] = metadata.get_image_datetime(image_exif)

    if image_dt is None:
        return None, False

    created = False
    # create year
    folder_year = Path(base_folder) / str(image_dt.year)
    if not folder_year.exists():
        folder_year.mkdir(parents=True, exist_ok=True)

    # create date
    folder_date = folder_year / image_dt.strftime('%Y-%m-%d')
    if not folder_date.exists():
        print(f"Creating new folder: {folder_date}")
        folder_date.mkdir(parents=True, exist_ok=True)
        created = True

    return str(folder_date), created


def _is_same_or_identical(src: Path, dest: Path) -> bool:
    """True if dest is the same file as src, or a byte-identical copy of it."""
    return os.path.samefile(src, dest) or filecmp.cmp(src, dest, shallow=False)


def free_group_stem(paths: List[Path], stem: str, folder: Path,
                    capture_exif: Optional[dict] = None,
                    time_cache: Optional[Dict[Path, Dict[str, Optional[datetime]]]] = None) -> str:
    """Pick the stem a group is stored under in folder.

    Returns stem, or stem_1, stem_2, ... : the first candidate where
      - every member's destination is absent or already holds an identical file, and
      - any *other* photo/video already stored under that stem is the same shot:
        same capture time to the second as this group (capture_exif is the group's
        primary metadata). That pairs a dual-slot RAW (slot 1) and JPEG (slot 2)
        imported card by card, but never two different shots that share a name.
        If either capture time is unknown, they are treated as different shots.
        Pass a shared time_cache to read each date folder's capture times once.
    Different files are therefore never overwritten, and re-importing the same
    card maps each group back onto the files it produced the first time.
    """
    own_suffixes = {p.suffix.lower() for p in paths}
    own_time = metadata.get_image_datetime(capture_exif) if capture_exif else None
    n = 0
    while True:
        candidate = stem if n == 0 else f"{stem}_{n}"
        dests = [(p, folder / (candidate + p.suffix)) for p in paths]
        if all(not d.exists() or _is_same_or_identical(p, d) for p, d in dests):
            if all(d.exists() for _, d in dests):
                return candidate  # the whole group is already here
            others = _other_media_under(folder, candidate, own_suffixes)
            if not others or (own_time is not None and all(_capture_time(o, time_cache) == own_time for o in others)):
                return candidate
        n += 1


def _other_media_under(folder: Path, stem: str, own_suffixes: set) -> List[Path]:
    """Photos/videos stored as <stem>.<ext> in folder whose ext isn't one of ours."""
    # Probe the few possible names instead of listing the folder (big shoot days).
    # Upper- and lower-case variants cover case-sensitive volumes; on APFS one hit suffices.
    found = []
    for ext in media.PRIMARY_EXTENSIONS:
        if ext in own_suffixes:
            continue
        for variant in (ext.upper(), ext):
            candidate = folder / f"{stem}{variant}"
            if candidate.exists():
                found.append(candidate)
                break
    return found


def _read_capture_times(paths: List[Path]) -> Dict[str, Optional[datetime]]:
    """Capture times keyed by lower-cased file name: one exiftool call, mtime for NEV."""
    times: Dict[str, Optional[datetime]] = {}
    exif_paths = []
    for path in paths:
        if path.suffix.lower() in media.MTIME_DATED_EXTENSIONS:
            try:
                times[path.name.lower()] = metadata.get_image_datetime(metadata.file_modify_date(path))
            except OSError:
                times[path.name.lower()] = None
        else:
            exif_paths.append(str(path))
    lookup = metadata.get_batch_exif(exif_paths) if exif_paths else {}
    for p in exif_paths:
        exif = lookup.get(p)
        times[Path(p).name.lower()] = metadata.get_image_datetime(exif) if exif else None
    return times


def _capture_time(path: Path,
                  time_cache: Optional[Dict[Path, Dict[str, Optional[datetime]]]] = None) -> Optional[datetime]:
    """Capture time of a file already in the library.

    With a time_cache, the first lookup in a folder reads every photo/video in it
    with a single exiftool call; later lookups are free. Files that appear after
    that (imported in this run) are added by the caller or read on a miss.
    """
    if time_cache is None:
        return _read_capture_times([path]).get(path.name.lower())
    folder = path.parent
    if folder not in time_cache:
        try:
            media_files = [f for f in folder.iterdir()
                           if f.suffix.lower() in media.PRIMARY_EXTENSIONS and not f.name.startswith(".")]
        except OSError:
            media_files = []
        time_cache[folder] = _read_capture_times(media_files)
    key = path.name.lower()
    if key not in time_cache[folder]:
        time_cache[folder].update(_read_capture_times([path]))
    return time_cache[folder].get(key)
