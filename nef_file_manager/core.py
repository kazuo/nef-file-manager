"""The organize pipeline. Every public name of the package is re-exported here, so
`from nef_file_manager.core import ...` keeps working; the code lives in one module
per spec area (see docs/specs/changes/2026-12-05-refactor-split-core)."""
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import discovery, layout, media, metadata, result, transfer
from .discovery import overlap_error
from .layout import create_folder, free_group_stem
from .media import MTIME_DATED_EXTENSIONS, PRIMARY_EXTENSIONS, pick_primary
from .metadata import file_modify_date, get_batch_exif, get_image_datetime
from .result import SUMMARY_LABEL_WIDTH, OrganizeResult
from .transfer import TransferOutcome, transfer_single_file
from .volume import eject_volume, get_mount_point


def organize_raw_files(from_folder: str, to_folder: str, copy_only: bool = False) -> result.OrganizeResult:
    error = discovery.overlap_error(from_folder, to_folder)
    if error:
        print(error)
        return result.OrganizeResult(refused=True)

    stats = result.OrganizeResult()
    print(f"Indexing files in {from_folder} (Copy only: {copy_only})")

    # Step 1: Index files and group them by (directory, stem)
    t0 = time.time()
    file_groups = discovery.index_groups(from_folder, to_folder)
    stats.indexing_time = time.time() - t0

    if not file_groups:
        print("No files found to organize.")
        return stats

    # Step 2: Identify "primary" files for metadata extraction
    primary_files_map = _select_primaries(file_groups, stats)

    if not primary_files_map:
        print("No RAW/Image files found in groups.")
        return stats

    stats.total_groups = len(primary_files_map)

    # Step 3: Batch Metadata Extraction
    print(f"Extracting metadata for {len(primary_files_map)} file groups...")
    t0 = time.time()
    metadata_lookup = metadata.read_run_metadata(list(primary_files_map))
    stats.metadata_time = time.time() - t0

    # Step 4: Transfer groups
    t0 = time.time()
    time_cache: Dict[Path, Dict[str, Optional[datetime]]] = {}  # see layout.free_group_stem
    for file_path_str, (parent, stem) in primary_files_map.items():
        _place_group(file_path_str, stem, file_groups[(parent, stem)], metadata_lookup,
                     to_folder, copy_only, stats, time_cache)

    stats.transfer_time = time.time() - t0
    stats.print_summary(copy_only)
    return stats


def _select_primaries(file_groups: discovery.FileGroups,
                      stats: result.OrganizeResult) -> Dict[str, Tuple[Path, str]]:
    """Primary file of each group (path -> (folder, stem)); report groups with none (GRP-3)."""
    primary_files_map: Dict[str, Tuple[Path, str]] = {}
    for (parent, stem), paths in file_groups.items():
        candidate = media.pick_primary(paths)
        if candidate:
            primary_files_map[str(candidate)] = (parent, stem)
        else:
            stats.unsupported_groups += 1
            for p in sorted(paths):
                print(f"Left in place (unsupported type): {p}")
    return primary_files_map


def _place_group(file_path_str: str, stem: str, group: List[Path], metadata_lookup: Dict[str, dict],
                 to_folder: str, copy_only: bool, stats: result.OrganizeResult,
                 time_cache: Dict[Path, Dict[str, Optional[datetime]]]) -> None:
    """Put one group into its date folder and count the outcome in stats."""
    if file_path_str not in metadata_lookup:
        print(f"Could not get metadata for {file_path_str}")
        stats.groups_no_metadata.append(Path(file_path_str))
        stats.files_not_imported += len(group)
        return

    # Anything unexpected (unwritable target, file vanished) fails this group only;
    # files not yet attempted count as not imported (OUT-4).
    attempted: set = set()
    try:
        exif_data = metadata_lookup[file_path_str]
        to_image_folder, created = layout.create_folder(exif_data, to_folder)

        if created:
            stats.folders_created += 1

        if not to_image_folder:
            print(f"No capture date for {file_path_str}, left in place")
            stats.groups_no_date.append(Path(file_path_str))
            stats.files_not_imported += len(group)
            return

        dest_stem = layout.free_group_stem(group, stem, Path(to_image_folder), capture_exif=exif_data,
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
            outcome = transfer.transfer_single_file(file_to_move, to_image_folder, copy_only, dest_name=dest_name)
            if outcome is transfer.TransferOutcome.TRANSFERRED:
                stats.files_transferred += 1
            elif outcome is transfer.TransferOutcome.SKIPPED:
                stats.files_already_present += 1
            else:
                stats.files_failed.append(file_to_move)
                stats.files_not_imported += 1
            attempted.add(file_to_move)  # only once counted, so a raise still counts it below
            folder_times = time_cache.get(Path(to_image_folder))
            if folder_times is not None and outcome is transfer.TransferOutcome.TRANSFERRED:
                folder_times[dest_name.lower()] = metadata.get_image_datetime(exif_data)

    except Exception as e:
        print(f"Error processing {file_path_str}: {e}")
        remaining = [f for f in group if f not in attempted]
        stats.files_failed.extend(remaining)
        stats.files_not_imported += len(remaining)
