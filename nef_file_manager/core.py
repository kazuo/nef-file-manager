"""The organize pipeline. Every public name of the package is re-exported here, so
`from nef_file_manager.core import ...` keeps working; the code lives in one module
per spec area (see docs/specs/changes/2026-12-05-refactor-split-core)."""
import os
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
    file_groups: Dict[Tuple[Path, str], List[Path]] = {}
    target_id = discovery._identity(Path(to_folder))

    for root, dirs, files in os.walk(from_folder):
        # Skip rejected folders
        if "_Rejected" in root.split(os.sep):
            continue

        # Skip hidden folders (.Trashes, .Spotlight-V100, ...) and never re-index
        # the target when it lives inside the source
        dirs[:] = [
            d for d in dirs
            if not d.startswith(".") and (target_id is None or discovery._identity(Path(root) / d) != target_id)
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
        candidate = media.pick_primary(paths)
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
    exif_paths = [p for p in primary_files_map if Path(p).suffix.lower() not in media.MTIME_DATED_EXTENSIONS]
    metadata_lookup = metadata.get_batch_exif(exif_paths)
    for p in primary_files_map:
        if Path(p).suffix.lower() in media.MTIME_DATED_EXTENSIONS:
            print(f"Using file modified time for {Path(p).name}")
            try:
                metadata_lookup[p] = metadata.file_modify_date(Path(p))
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
            to_image_folder, created = layout.create_folder(exif_data, to_folder)

            if created:
                stats.folders_created += 1

            if not to_image_folder:
                print(f"No capture date for {file_path_str}, left in place")
                stats.groups_no_date.append(Path(file_path_str))
                stats.files_not_imported += len(group)
            else:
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

    stats.transfer_time = time.time() - t0
    stats.print_summary(copy_only)
    return stats
