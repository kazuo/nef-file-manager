# KD-1: data loss when source and target overlap

- **Kind**: bug fix (KD-1)
- **Status**: done (2026-12-04)
- **Affects**: `system/cli.md`, `system/discovery.md`, `system/transfer.md`, `system/safety.md`, `known-defects.md`

## Why

If a file's destination is the file itself (for example, re-running the tool on `out/2023/2023-07-15` with target `out`), XFER-6 deletes the "existing destination", which is the source, and then the move/copy fails. The file is gone. The same happens when the target folder sits inside the source folder: already-organized files are rediscovered and "moved" onto themselves.

## What changes

Three layers of protection, outermost first:

1. **Source inside target is refused.** `nef ~/RAW/2023/2023-07-15 ~/RAW` -> `Error: Source folder '...' is inside target folder '...'.`, exit 1, nothing touched. Same for source == target. The Python API (`organize_raw_files`) refuses the same way (prints the error, returns, no summary).
2. **Target inside source is skipped during discovery.** `nef ~/Pictures ~/Pictures/RAW` still works; files already under `~/Pictures/RAW` are not indexed.
3. **Same-file guard per transfer.** If the destination is the same file as the source (`os.path.samefile`, which also catches symlinks and case-insensitive name matches on APFS), nothing is deleted or transferred; prints `Skipping <name>: already at destination` and returns `False`.

## Decisions

- Refuse rather than silently skip when source is inside target: running on part of your own library is almost certainly a mistake, and an error is clearer than a run that does nothing.
- Allow target inside source (skip its subtree) rather than refuse: it is a reasonable layout (`~/Pictures` -> `~/Pictures/RAW`) and skipping is safe.
- The same-file skip returns `False`, so it is not counted in "files moved/copied". It is not distinguished from a failure in the return value; KD-7 (result object) will address that.

## Out of scope

- Name collisions between *different* files (KD-2).
- Deleting the destination before a failed transfer (KD-8).
