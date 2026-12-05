# Delta: KD-1 data loss when source and target overlap

## Added

- `CLI-13` (in `system/cli.md`) After resolution (CLI-8), if the source equals the target or is inside it, the CLI MUST print `Error: Source folder '<src>' is inside target folder '<tgt>'.` and exit with status 1 without calling `organize_raw_files` or eject. [BASELINE]
- `DISC-4` (in `system/discovery.md`) If `from_folder` equals `to_folder` or is inside it (after `Path.resolve()`), `organize_raw_files` MUST print the CLI-13 error and return without indexing, transferring, or printing a summary. [BASELINE]
- `DISC-5` (in `system/discovery.md`) If `to_folder` is inside `from_folder`, discovery MUST skip the `to_folder` subtree. Example: source `~/Pictures`, target `~/Pictures/RAW` -> `~/Pictures/RAW/**` is never indexed. [BASELINE]
- `XFER-10` (in `system/transfer.md`) If the destination exists and is the same file as the source (`os.path.samefile`), the file MUST NOT be deleted or transferred; print `Skipping <name>: already at destination` and return `False`. [BASELINE]

## Changed after review (2026-12-04)

- DISC-4/DISC-5/CLI-13 compare folders by identity (device + inode), not by path text: on case-insensitive APFS, `~/pictures/raw` and `~/Pictures/RAW` are the same folder, and the text comparison let a run re-sort the whole library.

## Modified

- `XFER-6`: "deleted first" now applies only when the destination is a different file (XFER-10). Note on KD-1 removed.
- `SAFE-1`: "(holds, except via KD-1)" -> "(holds)".
- `SAFE-4`: KD-1 removed from the list of violations.

## Tests (`tests/test_kd1_source_target_overlap.py`)

| Req | Test case | Status |
|---|---|---|
| XFER-10 | `transfer_single_file` with dest == src (move and copy): file still present with original content, returns `False`, skip message printed | N |
| XFER-10 | dest is a symlink to src: src survives | N |
| DISC-4 | pipeline with source = `target/2023/2023-07-15` (move and copy): files untouched, error printed, no summary, `get_batch_exif` not called | N |
| DISC-4 | source == target: refused | N |
| DISC-5 | source contains target with an already-organized file: that file is untouched and not re-indexed; new files are organized | N |
| CLI-13 | CLI with source inside target: `SystemExit(1)`, error message, `organize_raw_files` and `eject_volume` not called | N |
| CLI-13 | CLI with target inside source: `organize_raw_files` called normally | N |
