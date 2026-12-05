# Destination, transfer, and summary

Baseline at commit `1f8a6df`. Conventions: `../README.md`.

## Destination layout (`create_folder`)

- DEST-1 Folder is `<target>/<YYYY>/<YYYY-MM-DD>` using the capture datetime (camera local time). [BASELINE]
- DEST-2 Year and date folders MUST be created if absent, with parents. [BASELINE]
- DEST-3 Prints `Creating new folder: <path>` and reports `created=True` only when the **date** folder is newly made. Creating only the year folder does not count. [BASELINE]
- DEST-4 No date -> `(None, False)`, nothing created. [BASELINE]

## Transfer

- XFER-1 If a group's primary has no metadata entry, MUST print `Could not get metadata for <path>` and skip the **whole** group. [BASELINE]
- XFER-2 If metadata exists but has no valid date, DEST-4 applies: the group is skipped **silently** (no message, not counted as transferred). [BASELINE] [OPEN: should warn] (see KD-9)
- XFER-3 Otherwise ALL files in the group are transferred into the date folder, preserving filenames (no renaming, no subfolder structure kept). [BASELINE]
- XFER-4 Per file: print `Moving: <name> -> <dir>` or `Copying: <name> -> <dir>`. [BASELINE]
- XFER-5 Move mode MUST use `shutil.move` after clearing macOS file flags (`os.chflags(src, 0)`); copy mode MUST use `rsync -ah <src> <temp>` and leave the source in place. Both write to the temp name from XFER-11. [BASELINE]
- XFER-6 If the destination file already exists and is a different file (XFER-10), it is **replaced** (flags cleared just before the XFER-11 rename). There is no skip, rename, or compare. [BASELINE] [OPEN: overwrite intended?] (see KD-2)
- XFER-10 If the destination exists and is the same file as the source (`os.path.samefile`: same path, symlink, or case-insensitive name match), the file MUST NOT be deleted or transferred; print `Skipping <name>: already at destination` and return `False` (not counted as transferred). [BASELINE] (fixed KD-1)
- XFER-11 The new file MUST be written to `<dest_dir>/.<name>.partial` and then renamed over `<dest_dir>/<name>` with `os.replace`. An existing destination MUST remain intact until that rename. On failure, the temp file MUST be removed if the source still exists, and kept otherwise (it may be the only copy). [BASELINE] (fixed KD-8)
- XFER-7 Any exception (including `rsync` non-zero exit) MUST be caught, printed as `Error transferring <name>: <err>`, and yield `False`; processing continues with the next file. [BASELINE]
- XFER-8 Empty source directories are left behind in move mode. [BASELINE]
- XFER-9 Files are processed sequentially; there is no concurrency. [BASELINE]

## Summary and statistics

- OUT-1 After transfer, MUST print a block delimited by `====` lines titled `ORGANIZATION SUMMARY` containing: file groups processed (count of groups with a primary file, not groups successfully transferred), files copied/moved (count of successful per-file transfers), folders created (DEST-3 count), indexing/metadata/transfer phase durations (2 decimals), and total elapsed. [BASELINE]
- OUT-2 The verb is `copied` in copy mode, `moved` otherwise. [BASELINE]
- OUT-3 No summary is printed on the early-return paths DISC-3 and GRP-4. [BASELINE]

## Tests

| Req | Test case | Status |
|---|---|---|
| DEST-1/2 | real `tmp_path`: returns `<base>/2023/2023-07-15`, dirs exist | N (existing `test_create_folder` is mock-only; replace) |
| DEST-3 | first call `created=True`; second call same date `False`; new date in existing year `True`; new year `True` | N |
| DEST-3 | year folder pre-exists, date does not -> `True`; date pre-exists -> `False` and no "Creating new folder" output | N |
| DEST-4 | no date -> `(None, False)`, nothing created under base | N |
| DEST | single-digit month/day zero-padded; Dec 31 23:59:59 stays in its own day | N |
| XFER-1 | primary missing from metadata: message printed, whole group (all members) untouched, other groups still processed | N |
| XFER-2 | metadata with invalid/no date: group untouched, no message (documents KD-9) | N, KD-9 |
| XFER-3 | group of NEF+JPG+xmp lands in one date folder with the same filenames; two dates split across two folders | N |
| XFER-4 | `Moving:` / `Copying:` messages | N |
| XFER-5 | move: source gone, dest content equal, `os.chflags` called on source | E (`test_transfer_single_file_move`, real fs) |
| XFER-5 | copy: rsync argv is `['rsync','-ah',src,<dest_dir>/.<name>.partial]`, then `os.replace(temp, dest)` | E (`test_transfer_single_file_copy_rsync`) |
| XFER-6 | dest exists with different content -> replaced (move and copy, real rsync); immutable dest replaced; no temp left | E (`tests/test_kd8_atomic_replace.py`) |
| XFER-11 | partial write then failure (rsync and move) -> existing dest keeps old content, source intact, no temp left | E (`tests/test_kd8_atomic_replace.py`) |
| XFER-10 | dest == src (move and copy) and dest symlinked to src: file intact, returns `False`, skip message | E (`tests/test_kd1_source_target_overlap.py`) |
| XFER-7 | rsync `CalledProcessError` -> returns False, error printed, subsequent files still transferred; `shutil.move` raising -> False | N |
| XFER-8 | empty source dirs remain after move | N |
| XFER-9 | processing order does not matter to outcome (no assertion on order) | N/A |
| OUT-1 | summary contains `ORGANIZATION SUMMARY`, group count, files count, folders created, three phase lines, total; use `fixed_clock` for durations | N |
| OUT-1 | counts: 2 groups with 3 files each, one group skipped for metadata -> groups processed counts all primaries (including the skipped one), files = successful transfers, folders = new date folders | N |
| OUT-2 | `Copied` wording in copy mode; `Moved` in move mode (`Files copied:`/`Files moved:`) | N |
| OUT-3 | no summary on DISC-3 and GRP-4 paths | N (see `discovery.md`) |

Defect characterization tests for this area (KD-2, KD-10) live in `../known-defects.md`.
