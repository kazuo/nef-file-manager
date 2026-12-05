"""File types: which media the Nikon Z6III/Z5IIC/Z8 write and which file in a group is primary (GRP-2)."""
from pathlib import Path
from typing import List, Optional


# Media files written by the Nikon Z6III, Z5IIC and Z8, in primary-file priority order
# (the first present in a group is the one whose date is used). Matched case-insensitively.
PRIMARY_EXTENSIONS: List[str] = ['.nef', '.jpg', '.jpeg', '.hif', '.heif', '.heic', '.mov', '.mp4', '.nev']


# exiftool cannot read these; their date comes from the file's modified time instead.
MTIME_DATED_EXTENSIONS = {'.nev'}


def pick_primary(paths: List[Path]) -> Optional[Path]:
    """The group member whose date is used: first by PRIMARY_EXTENSIONS order, case-insensitive."""
    for ext in PRIMARY_EXTENSIONS:
        for p in sorted(paths):
            if p.suffix.lower() == ext:
                return p
    return None
