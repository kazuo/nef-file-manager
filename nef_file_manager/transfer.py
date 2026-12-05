"""Moving or copying one file safely: temp name, then atomic rename (XFER)."""
import filecmp
import os
import secrets
import shutil
import subprocess
from enum import Enum
from pathlib import Path
from typing import Optional


class TransferOutcome(Enum):
    TRANSFERRED = "transferred"
    SKIPPED = "skipped"      # already at the destination (same file or identical copy)
    FAILED = "failed"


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
