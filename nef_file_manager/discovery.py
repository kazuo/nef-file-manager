"""Source/target overlap checks (DISC-4, DISC-5)."""
import os
from pathlib import Path
from typing import Optional, Tuple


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
