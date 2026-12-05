"""Finding the mount point of a path and ejecting external volumes (EJ)."""
import os
import subprocess
from pathlib import Path
from typing import Optional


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
