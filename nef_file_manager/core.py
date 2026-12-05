import filecmp
import json
import os
import re
import secrets
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional, Dict, List, Tuple

# Media files written by the Nikon Z6III, Z5IIC and Z8, in primary-file priority order
# (the first present in a group is the one whose date is used). Matched case-insensitively.
PRIMARY_EXTENSIONS: List[str] = ['.nef', '.jpg', '.jpeg', '.hif', '.heif', '.heic', '.mov', '.mp4', '.nev']
# exiftool cannot read these; their date comes from the file's modified time instead.
MTIME_DATED_EXTENSIONS = {'.nev'}

# Width of the summary's label column: the longest label plus one space
SUMMARY_LABEL_WIDTH = len("File groups processed: ")


class TransferOutcome(Enum):
    TRANSFERRED = "transferred"
    SKIPPED = "skipped"      # already at the destination (same file or identical copy)
    FAILED = "failed"


@dataclass
class OrganizeResult:
    """What a run did. `complete` is False if any supported file was left behind."""
    refused: bool = False
    total_groups: int = 0
    files_transferred: int = 0
    files_already_present: int = 0
    files_failed: List[Path] = field(default_factory=list)
    groups_no_metadata: List[Path] = field(default_factory=list)  # primary file of each group
    groups_no_date: List[Path] = field(default_factory=list)      # primary file of each group
    files_not_imported: int = 0
    folders_created: int = 0
    groups_renamed: int = 0
    unsupported_groups: int = 0
    start_time: float = field(default_factory=time.time)
    indexing_time: float = 0
    metadata_time: float = 0
    transfer_time: float = 0

    @property
    def complete(self) -> bool:
        return not self.refused and self.files_not_imported == 0

    def print_summary(self, copy_only: bool):
        total_time = time.time() - self.start_time
        action = "Copied" if copy_only else "Moved"
        status = "complete" if self.complete else f"INCOMPLETE ({self.files_not_imported} file(s) not imported)"

        print("\n" + "="*40)
        print("ORGANIZATION SUMMARY")
        print("="*40)

        def line(label: str, value: str) -> None:
            print(f"{label:<{SUMMARY_LABEL_WIDTH}}{value}")  # values line up in one column

        line("File groups processed:", f"{self.total_groups}")
        line(f"Files {action.lower()}:", f"{self.files_transferred}")
        line("Files already present:", f"{self.files_already_present}")
        line("Files failed:", f"{len(self.files_failed)}")
        line("Groups no metadata:", f"{len(self.groups_no_metadata)}")
        line("Groups no date:", f"{len(self.groups_no_date)}")
        line("Folders created:", f"{self.folders_created}")
        line("Groups renamed:", f"{self.groups_renamed}")
        line("Unsupported groups:", f"{self.unsupported_groups}")
        print("-"*40)
        line("Indexing phase:", f"{self.indexing_time:.2f}s")
        line("Metadata phase:", f"{self.metadata_time:.2f}s")
        line("Transfer phase:", f"{self.transfer_time:.2f}s")
        line("Total time elapsed:", f"{total_time:.2f}s")
        print("-"*40)
        line("Result:", f"{status}")
        print("="*40)


def _identity(path: Path) -> Optional[Tuple[int, int]]:
    """(device, inode) of an existing path, else None. Identity, not spelling:
    on case-insensitive APFS, ~/pictures/raw and ~/Pictures/RAW are one folder."""
    try:
        st = os.stat(path)
    except OSError:
        return None
    return (st.st_dev, st.st_ino)


def overlap_error(from_folder: str, to_folder: str) -> Optional[str]:
    """Return an error message if the source is the target or lies inside it."""
    src, tgt = Path(from_folder).resolve(), Path(to_folder).resolve()
    tgt_id = _identity(tgt)
    if src.is_relative_to(tgt) or (tgt_id and any(_identity(p) == tgt_id for p in (src, *src.parents))):
        return f"Error: Source folder '{src}' is inside target folder '{tgt}'."
    return None


def organize_raw_files(from_folder: str, to_folder: str, copy_only: bool = False) -> OrganizeResult:
    error = overlap_error(from_folder, to_folder)
    if error:
        print(error)
        return OrganizeResult(refused=True)

    stats = OrganizeResult()
    print(f"Indexing files in {from_folder} (Copy only: {copy_only})")
    
    # Step 1: Index files and group them by (directory, stem)
    t0 = time.time()
    file_groups: Dict[Tuple[Path, str], List[Path]] = {}
    target_id = _identity(Path(to_folder))

    for root, dirs, files in os.walk(from_folder):
        # Skip rejected folders
        if "_Rejected" in root.split(os.sep):
            continue

        # Skip hidden folders (.Trashes, .Spotlight-V100, ...) and never re-index
        # the target when it lives inside the source
        dirs[:] = [
            d for d in dirs
            if not d.startswith(".") and (target_id is None or _identity(Path(root) / d) != target_id)
        ]

        root_path = Path(root)
        for file in files:
            # Skip hidden files: AppleDouble ._*, .DS_Store, our own .partial temp files
            if file.startswith("."):
                continue
            fp = root_path / file
            # Group by stem to keep NEF, JPG, MOV together
            key = (fp.parent, fp.stem)
            if key not in file_groups:
                file_groups[key] = []
            file_groups[key].append(fp)
    
    stats.indexing_time = time.time() - t0

    if not file_groups:
        print("No files found to organize.")
        return stats

    # Step 2: Identify "primary" files for metadata extraction
    primary_files_map: Dict[str, Tuple[Path, str]] = {} # path_str -> (parent, stem)
    
    for (parent, stem), paths in file_groups.items():
        candidate = pick_primary(paths)
        if candidate:
            primary_files_map[str(candidate)] = (parent, stem)
        else:
            stats.unsupported_groups += 1
            for p in sorted(paths):
                print(f"Left in place (unsupported type): {p}")

    if not primary_files_map:
        print("No RAW/Image files found in groups.")
        return stats
        
    stats.total_groups = len(primary_files_map)

    # Step 3: Batch Metadata Extraction
    print(f"Extracting metadata for {len(primary_files_map)} file groups...")
    t0 = time.time()
    exif_paths = [p for p in primary_files_map if Path(p).suffix.lower() not in MTIME_DATED_EXTENSIONS]
    metadata_lookup = get_batch_exif(exif_paths)
    for p in primary_files_map:
        if Path(p).suffix.lower() in MTIME_DATED_EXTENSIONS:
            print(f"Using file modified time for {Path(p).name}")
            try:
                metadata_lookup[p] = file_modify_date(Path(p))
            except OSError as e:
                print(f"Could not read modified time of {p}: {e}")
    stats.metadata_time = time.time() - t0

    # Step 4: Transfer groups
    t0 = time.time()
    time_cache: Dict[Path, Dict[str, Optional[datetime]]] = {}  # see free_group_stem
    for file_path_str, (parent, stem) in primary_files_map.items():
        group = file_groups[(parent, stem)]
        if file_path_str not in metadata_lookup:
            print(f"Could not get metadata for {file_path_str}")
            stats.groups_no_metadata.append(Path(file_path_str))
            stats.files_not_imported += len(group)
            continue
            
        # Anything unexpected (unwritable target, file vanished) fails this group only;
        # files not yet attempted count as not imported (OUT-4).
        attempted: set = set()
        try:
            exif_data = metadata_lookup[file_path_str]
            to_image_folder, created = create_folder(exif_data, to_folder)

            if created:
                stats.folders_created += 1

            if not to_image_folder:
                print(f"No capture date for {file_path_str}, left in place")
                stats.groups_no_date.append(Path(file_path_str))
                stats.files_not_imported += len(group)
            else:
                dest_stem = free_group_stem(group, stem, Path(to_image_folder), capture_exif=exif_data,
                                            time_cache=time_cache)
                # free_group_stem guarantees existing destinations are identical, so if all
                # exist the group was imported before and there is nothing to report.
                already_imported = all(
                    (Path(to_image_folder) / (dest_stem + p.suffix)).exists() for p in group
                )
                if dest_stem != stem and not already_imported:
                    print(f"Name conflict in {to_image_folder}: {stem} -> {dest_stem}")
                    stats.groups_renamed += 1
                # Transfer ALL files in this group (NEF, JPG, MOV, etc)
                for file_to_move in group:
                    dest_name = dest_stem + file_to_move.suffix
                    outcome = transfer_single_file(file_to_move, to_image_folder, copy_only, dest_name=dest_name)
                    if outcome is TransferOutcome.TRANSFERRED:
                        stats.files_transferred += 1
                    elif outcome is TransferOutcome.SKIPPED:
                        stats.files_already_present += 1
                    else:
                        stats.files_failed.append(file_to_move)
                        stats.files_not_imported += 1
                    attempted.add(file_to_move)  # only once counted, so a raise still counts it below
                    folder_times = time_cache.get(Path(to_image_folder))
                    if folder_times is not None and outcome is TransferOutcome.TRANSFERRED:
                        folder_times[dest_name.lower()] = get_image_datetime(exif_data)

        except Exception as e:
            print(f"Error processing {file_path_str}: {e}")
            remaining = [f for f in group if f not in attempted]
            stats.files_failed.extend(remaining)
            stats.files_not_imported += len(remaining)

    stats.transfer_time = time.time() - t0
    stats.print_summary(copy_only)
    return stats


def pick_primary(paths: List[Path]) -> Optional[Path]:
    """The group member whose date is used: first by PRIMARY_EXTENSIONS order, case-insensitive."""
    for ext in PRIMARY_EXTENSIONS:
        for p in sorted(paths):
            if p.suffix.lower() == ext:
                return p
    return None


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


def create_folder(image_exif: dict, base_folder: str) -> Tuple[Optional[str], bool]:
    image_dt: Optional[datetime] = get_image_datetime(image_exif)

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
    own_time = get_image_datetime(capture_exif) if capture_exif else None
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
    for ext in PRIMARY_EXTENSIONS:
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
        if path.suffix.lower() in MTIME_DATED_EXTENSIONS:
            try:
                times[path.name.lower()] = get_image_datetime(file_modify_date(path))
            except OSError:
                times[path.name.lower()] = None
        else:
            exif_paths.append(str(path))
    lookup = get_batch_exif(exif_paths) if exif_paths else {}
    for p in exif_paths:
        exif = lookup.get(p)
        times[Path(p).name.lower()] = get_image_datetime(exif) if exif else None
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
            media = [f for f in folder.iterdir()
                     if f.suffix.lower() in PRIMARY_EXTENSIONS and not f.name.startswith(".")]
        except OSError:
            media = []
        time_cache[folder] = _read_capture_times(media)
    key = path.name.lower()
    if key not in time_cache[folder]:
        time_cache[folder].update(_read_capture_times([path]))
    return time_cache[folder].get(key)


def _clear_flags(path: Path) -> None:
    try:
        os.chflags(path, 0)
    except AttributeError:
        pass


def transfer_single_file(file_path: Path, to_image_folder: str, copy_only: bool = False,
                         dest_name: Optional[str] = None) -> TransferOutcome:
    """Transfers a single file to the destination. Never raises.

    The file is first written to a hidden temp name in the destination folder and
    then renamed over the destination, so an existing destination file is only
    replaced once the new one is complete. dest_name defaults to the source name.
    The temp name is unique per transfer, so a stale temp is never reused and a
    temp kept as the only copy (see below) is never overwritten.
    """
    dest_path = Path(to_image_folder) / (dest_name or file_path.name)
    temp_path = dest_path.with_name(f".{dest_path.name}.{secrets.token_hex(4)}.partial")

    try:
        if dest_path.exists() and os.path.samefile(file_path, dest_path):
            print(f"Skipping {file_path.name}: already at destination")
            return TransferOutcome.SKIPPED

        renamed = f" as {dest_path.name}" if dest_path.name != file_path.name else ""

        if copy_only and dest_path.exists() and filecmp.cmp(file_path, dest_path, shallow=False):
            print(f"Already imported: {file_path.name}{renamed}")
            return TransferOutcome.SKIPPED

        if not copy_only:
            _clear_flags(file_path)

        action = "Copying" if copy_only else "Moving"
        print(f"{action}: {file_path.name} -> {to_image_folder}{renamed}")

        if copy_only:
            subprocess.run(['rsync', '-ah', str(file_path), str(temp_path)], check=True)
        else:
            shutil.move(file_path, temp_path)

        if dest_path.exists():
            _clear_flags(dest_path)
        os.replace(temp_path, dest_path)
        return TransferOutcome.TRANSFERRED
    except Exception as e:
        print(f"Error transferring {file_path.name}: {e}")
        # Drop a partial temp file, but only while the source is still intact:
        # if a move already removed the source, the temp file is the only copy.
        try:
            if temp_path.exists():
                if file_path.exists():
                    temp_path.unlink()
                else:
                    print(f"Only copy of {file_path.name} kept at {temp_path}")
        except OSError as cleanup_error:
            print(f"Could not remove temporary file {temp_path}: {cleanup_error}")
        return TransferOutcome.FAILED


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


def get_mount_point(path: str) -> Optional[str]:
    """Find the mount point for a given path on macOS."""
    p = Path(path).resolve()
    while True:
        if os.path.ismount(str(p)):
            return str(p)
        if p == p.parent:
            break
        p = p.parent
    return None


def eject_volume(path: str):
    """Eject the volume containing the given path if it is an external volume."""
    mount_point = get_mount_point(path)
    if not mount_point:
        print(f"Could not find mount point for {path}")
        return

    if not mount_point.startswith("/Volumes/"):
        print(f"Path {path} is not on an external volume (Mount point: {mount_point})")
        return

    print(f"Ejecting volume: {mount_point}")
    result = subprocess.run(['diskutil', 'eject', mount_point], capture_output=True, text=True)
    if result.returncode == 0:
        print("Volume ejected successfully.")
    else:
        print(f"Failed to eject volume: {result.stderr.strip()}")
