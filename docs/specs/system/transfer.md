# Destination, transfer, and summary

Baseline at commit `1f8a6df`. Conventions: `../README.md`.

## Destination layout (`create_folder`)

- DEST-1 Folder is `<target>/<YYYY>/<YYYY-MM-DD>` using the capture datetime (camera local time). [BASELINE]
- DEST-2 Year and date folders MUST be created if absent, with parents. [BASELINE]
- DEST-3 Prints `Creating new folder: <path>` and reports `created=True` only when the **date** folder is newly made. Creating only the year folder does not count. [BASELINE]
- DEST-4 No date -> `(None, False)`, nothing created. [BASELINE]

## Transfer

- XFER-1 If a group's primary has no metadata entry, MUST print `Could not get metadata for <path>` and skip the **whole** group; it is listed in `groups_no_metadata` and all its files count as not imported (OUT-4). [BASELINE]
- XFER-2 If metadata exists but has no valid date, DEST-4 applies: the group is left in place, MUST print `No capture date for <primary>, left in place`, is listed in `groups_no_date`, and all its files count as not imported (OUT-4). [BASELINE] (fixed KD-9)
- XFER-3 Otherwise ALL files in the group are transferred into the date folder, preserving filenames (no renaming, no subfolder structure kept). [BASELINE]
- XFER-4 Per file: print `Moving: <name> -> <dir>` or `Copying: <name> -> <dir>`. [BASELINE]
- XFER-5 Move mode MUST use `shutil.move` after clearing macOS file flags (`os.chflags(src, 0)`); copy mode MUST use `rsync -ah <src> <temp>` and leave the source in place. Both write to the temp name from XFER-11. [BASELINE]
- XFER-6 A destination file is only ever replaced when it is byte-identical to the source, in move mode (XFER-14); flags are cleared just before the XFER-11 rename. Differing files are never overwritten (XFER-12). [BASELINE] (fixed KD-2)
- XFER-10 If the destination exists and is the same file as the source (`os.path.samefile`: same path, symlink, or case-insensitive name match), the file MUST NOT be deleted or transferred; print `Skipping <name>: already at destination` and return `TransferOutcome.SKIPPED` (counted as already present). [BASELINE] (fixed KD-1)
- XFER-11 The new file MUST be written to a hidden temp name unique to this transfer, `<dest_dir>/.<name>.<8 hex>.partial`, and then renamed over `<dest_dir>/<name>` with `os.replace`. An existing destination MUST remain intact until that rename. On failure, the temp file MUST be removed if the source still exists; otherwise it is the only copy, MUST be kept, and the run MUST print `Only copy of <name> kept at <temp>`. A failure to remove the temp MUST be printed, not raised. Because the name is unique, a stale temp is never reused and a kept only-copy is never overwritten. [BASELINE] (fixed KD-8; hardened after review 2026-12-04)
  - Why: the temp file sits in the destination folder so the rename stays on one filesystem and is atomic. After a failure it is deleted only if the source still exists; otherwise it may be the only copy.
- XFER-12 For each group, the destination stem MUST be the first of `<stem>`, `<stem>_1`, `<stem>_2`, ... for which every member's destination `<stem'><suffix>` is absent, is the source itself, or is byte-identical to the member. Additionally, unless every member is already present: if the candidate already holds another photo/video (a `PRIMARY_EXTENSIONS` file with a suffix the group doesn't have), it MUST be the same shot, meaning the same capture time to the second as the group's primary (exiftool; mtime for NEV). Otherwise, or if either time is unknown, the candidate is rejected. Examples: dual-slot RAW (slot 1) and JPEG (slot 2) of one shot, imported card by card -> `DSC_0001.NEF`, `DSC_0001.JPG` (paired); `100/DSC_0001.NEF` at 10:00 and `101/DSC_0001.JPG` at 11:30 -> `DSC_0001.NEF`, `DSC_0001_1.JPG`. Owner decision 2026-12-04. Capture times of a date folder's existing photos/videos MUST be read at most once per run with a single exiftool call (cached; files imported during the run are added from their known metadata), not once per conflicting file. All members use that stem, so sidecars stay paired. Example: `100/DSC_0001.NEF` and `101/DSC_0001.{NEF,xmp}` on one day -> `DSC_0001.NEF`, `DSC_0001_1.NEF`, `DSC_0001_1.xmp`. [BASELINE] (fixed KD-2)
  - Why: renaming the whole group is an owner decision (2026-12-04); skip-and-report would leave files on the card and stop-the-run lets one conflict block the import. Renaming the group as a unit keeps sidecars paired; the cost is that an edited sidecar in the library (e.g. an `.xmp` changed by Lightroom) makes a re-import create a `_1` copy. A different file type already under the name pairs only when capture times match to the second (owner decision), so dual-slot RAW + JPEG imported card by card stays paired.
- XFER-13 If the chosen stem differs from the original and at least one member is not yet at its destination, MUST print `Name conflict in <dir>: <stem> -> <stem'>` and count the group in `Groups renamed`. Per-file messages end with ` as <newname>` when renamed. [BASELINE]
- XFER-14 Copy mode: if the destination is byte-identical to the source, MUST print `Already imported: <name>` (plus ` as <newname>` when renamed), transfer nothing, and return `TransferOutcome.SKIPPED` (counted as already present). Move mode transfers as usual (replacing the identical copy, emptying the card). [BASELINE]
- XFER-7 Any exception (including `rsync` non-zero exit) MUST be caught, printed as `Error transferring <name>: <err>`, and yield `TransferOutcome.FAILED` (listed in `files_failed`, counts as not imported); processing continues with the next file. [BASELINE]
- XFER-8 Empty source directories are left behind in move mode. [BASELINE]
- XFER-9 Files are processed sequentially; there is no concurrency. [BASELINE]

## Summary and statistics

- OUT-1 After transfer, MUST print a block delimited by `====` lines titled `ORGANIZATION SUMMARY` containing: file groups processed (count of groups with a primary file, not groups successfully transferred), files copied/moved (count of successful per-file transfers), files already present, files failed, groups no metadata, groups no date, folders created (DEST-3 count), groups renamed (XFER-13 count), unsupported groups (GRP-3 count), indexing/metadata/transfer phase durations (2 decimals), total elapsed, and the OUT-4 `Result:` line. Each line is the label padded to 23 characters followed by the value, so all values line up in one column. [BASELINE] (aligned 2026-12-05)
- OUT-2 The verb is `copied` in copy mode, `moved` otherwise. [BASELINE]
- OUT-4 `organize_raw_files` MUST return an `OrganizeResult`. `complete` is true iff the run was not refused and `files_not_imported == 0`, where files not imported = failed files + all files of groups without metadata or date. Unsupported groups and already-present files do not count. The summary ends with `Result: complete` or `Result: INCOMPLETE (<n> file(s) not imported)`. Early returns DISC-3 and GRP-4 return a complete result; DISC-4 returns `refused=True` (not complete). [BASELINE] (fixed KD-7)
- OUT-5 `organize_raw_files` MUST NOT raise for per-group problems. An unexpected error while placing a group (e.g. unwritable target, a file vanishing mid-run) MUST print `Error processing <primary>: <err>`, add the group's files not yet counted to `files_failed` (a transfer that raises counts as failed), and continue with the next group. A NEV whose modified time can't be read is reported and falls under XFER-1. [BASELINE] (review 2026-12-04)
- OUT-3 No summary is printed on the early-return paths DISC-3 and GRP-4. [BASELINE]

## Tests

| Req | Test case | Status |
|---|---|---|
| DEST-1/2 | real `tmp_path`: returns `<base>/2023/2023-07-15`, dirs exist | E (`tests/test_baseline_transfer.py`) |
| DEST-3 | first call `created=True`; second call same date `False`; new date in existing year `True`; new year `True` | E (`tests/test_baseline_transfer.py`) |
| DEST-3 | year folder pre-exists, date does not -> `True`; date pre-exists -> `False` and no "Creating new folder" output | E (`tests/test_baseline_transfer.py`) |
| DEST-4 | no date -> `(None, False)`, nothing created under base | E (`tests/test_baseline_transfer.py`) |
| DEST | single-digit month/day zero-padded; Dec 31 23:59:59 stays in its own day | E (`tests/test_baseline_transfer.py`) |
| XFER-1 | primary missing from metadata: message printed, whole group (all members) untouched, other groups still processed | E (`tests/test_baseline_transfer.py`) |
| XFER-2 | dateless group: untouched, message, counted in `groups_no_date` and not-imported, run incomplete | E (`tests/test_kd7_kd9_result.py`) |
| XFER-3 | group of NEF+JPG+xmp lands in one date folder with the same filenames; two dates split across two folders | E (`tests/test_baseline_transfer.py`) |
| XFER-4 | `Moving:` / `Copying:` messages | E (`tests/test_baseline_transfer.py`) |
| XFER-5 | move: source gone, dest content equal, `os.chflags` called on source | E (`test_transfer_single_file_move`, real fs) |
| XFER-5 | copy: rsync argv is `['rsync','-ah',src,<dest_dir>/.<name>.partial]`, then `os.replace(temp, dest)` | E (`test_transfer_single_file_copy_rsync`) |
| XFER-6 | identical-content dest replaced in move mode; immutable dest replaced; no temp left (note: KD-8 tests use differing content via `transfer_single_file` directly, below the XFER-12 planner) | E (`tests/test_kd8_atomic_replace.py`, `tests/test_kd2_name_conflicts.py`) |
| XFER-11 | move succeeded but rename failed -> only copy kept, message, not overwritten by a later transfer; stale same-size/same-mtime temp never promoted; cleanup failure doesn't raise | E (`tests/test_kd8_atomic_replace.py`) |
| XFER-11 | partial write then failure (rsync and move) -> existing dest keeps old content, source intact, no temp left | E (`tests/test_kd8_atomic_replace.py`) |
| XFER-10 | dest == src (move and copy) and dest symlinked to src: file intact, returns `SKIPPED`, skip message | E (`tests/test_kd1_source_target_overlap.py`) |
| XFER-12/13 | same-name groups from two card folders (move and copy) -> `_1` group, pairs intact, message + summary count; existing `A`, `A_1` -> `A_2` | E (`tests/test_kd2_name_conflicts.py`) |
| XFER-12 | different-time RAW-only and JPG-only shots with one name -> not paired (`_1`), move and copy; re-run idempotent; dual-slot same-time RAW then JPEG imported separately -> paired; unreadable existing time -> not paired; a new WAV joins its already-imported group; 50-shot dual-slot second card -> at most 2 exiftool calls | E (`tests/test_kd2_name_conflicts.py`) |
| XFER-12/13 | re-run same card -> identical tree, no conflict message, 0 copied | E (`tests/test_kd2_name_conflicts.py`) |
| XFER-14 | identical dest: copy -> `Already imported`; move -> card emptied | E (`tests/test_kd2_name_conflicts.py`) |
| XFER-7 | `shutil.move` raising -> `FAILED`; in a run, other files still transferred and the failed one is in `files_failed` | E (`tests/test_kd7_kd9_result.py`) |
| XFER-7 | rsync `CalledProcessError` -> `FAILED`, error printed | E (`tests/test_kd8_atomic_replace.py`) |
| XFER-8 | empty source dirs remain after move | E (`tests/test_baseline_transfer.py`) |
| XFER-9 | processing order does not matter to outcome (no assertion on order) | N/A |
| OUT-1 | summary contains `ORGANIZATION SUMMARY`, group count, files count, folders created, three phase lines, total; use `fixed_clock` for durations | E (`tests/test_baseline_transfer.py`) |
| OUT-1 | counts: 2 groups with 3 files each, one group skipped for metadata -> groups processed counts all primaries (including the skipped one), files = successful transfers, folders = new date folders | E (`tests/test_baseline_transfer.py`) |
| OUT-1 | every `label: value` line has its value at column 23, move and copy | E (`tests/test_baseline_transfer.py`) |
| OUT-2 | `Copied` wording in copy mode; `Moved` in move mode (`Files copied:`/`Files moved:`) | E (`tests/test_baseline_transfer.py`) |
| OUT-4 | complete run; re-run counts already present; empty and unsupported-only cards complete; refused not complete; missing-metadata group counts all files; `Result:` lines | E (`tests/test_kd7_kd9_result.py`) |
| OUT-5 | unwritable target -> per-group error, 3 files not imported, INCOMPLETE summary, no exception; dangling NEV -> no metadata, other files transferred; a raising transfer still counts as failed | E (`tests/test_kd7_kd9_result.py`) |
| OUT-3 | no summary on DISC-3 and GRP-4 paths | E (`tests/test_baseline_discovery.py`) |

Defect characterization tests for this area (KD-10) live in `../known-defects.md`.
