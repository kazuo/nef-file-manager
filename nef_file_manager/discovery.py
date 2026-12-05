"""Finding the files to organize: overlap checks, walking the source, grouping (DISC, GRP-1)."""
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

FileGroups = Dict[Tuple[Path, str], List[Path]]  # (folder, stem) -> member files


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


def index_groups(from_folder: str, to_folder: str) -> FileGroups:
    """Walk the source and group files by (folder, stem), so a shot's NEF, JPG, MOV and
    sidecars stay together. Skips _Rejected (DISC-2), hidden files and folders (DISC-6)
    and the target when it lies inside the source (DISC-5)."""
    file_groups: FileGroups = {}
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

    return file_groups
