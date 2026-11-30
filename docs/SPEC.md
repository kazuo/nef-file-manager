# NEF File Manager: Specification (baseline v1)

Status: **baseline**. Describes behavior as implemented at commit `1f8a6df`. See `SPEC-GUIDE.md` for conventions and tag meanings (`[BASELINE]`, `[DEFECT]`, `[OPEN]`).

## 1. Purpose and scope

A macOS command-line tool that takes a folder of camera files (Nikon NEF raws plus JPG, HIF, MOV companions), reads each shot's capture date from EXIF via `exiftool`, and places the files into `<target>/<YYYY>/<YYYY-MM-DD>/`. It either moves files or copies them (via `rsync`), and can optionally eject the source volume afterward.

In scope: CLI, folder scanning, grouping, date extraction, destination layout, transfer, eject, console output.
Out of scope: GUI, renaming files, deduplication, content verification (checksums), non-macOS platforms, EXIF writing.

## 2. Environment and dependencies

- ENV-1 MUST run on Python >= 3.13 (`pyproject.toml`). [BASELINE]
- ENV-2 MUST have `exiftool` on `PATH`. No pre-flight check exists; if missing, see META-4. [BASELINE]
- ENV-3 Copy mode MUST have `rsync` on `PATH`. Eject MUST have `diskutil` (macOS). [BASELINE]
- ENV-4 Targets macOS. `os.chflags` is used when available and silently skipped when the platform lacks it. [BASELINE]
- ENV-5 Entry points: `python -m nef_file_manager ...` and `./run.sh ...` (wraps `uv run --frozen python -m nef_file_manager`). [BASELINE]

## 3. Public interface

### 3.1 CLI

```
python -m nef_file_manager [source] [target] [-s SOURCE] [-t TARGET] [-c|--copy] [-e|--eject]
```

- CLI-1 `source` and `target` are optional positionals. `-s/--source` and `-t/--target` are alternatives. [BASELINE]
- CLI-2 When both a flag and a positional are given for the same role, the flag wins. [BASELINE]
- CLI-3 If no source is given, source MUST default to `~/Pictures/Nikon Transfer 2` and print `Using default source folder: <path>`. If no target is given, target MUST default to `~/Pictures/RAW` and print `Using default target folder: <path>`. [BASELINE]
- CLI-4 `~` in supplied paths MUST be expanded. Leading/trailing whitespace in supplied paths MUST NOT be stripped. [BASELINE]
- CLI-5 If the source does not exist, and the supplied source string does not end with a space, the CLI MUST retry with one trailing space appended (Nikon volume names such as `/Volumes/NIKON `). If that exists it is used. [BASELINE]
- CLI-6 If the source still does not exist, the CLI MUST print `Error: Source folder <repr(path)> does not exist.` and exit with status 1, without touching the target. [BASELINE]
- CLI-7 If the target does not exist, the CLI MUST print `Target folder '<path>' does not exist. Creating it...` and create it with parents. [BASELINE]
- CLI-8 Source and target MUST be resolved (`Path.resolve()`, symlinks followed) before use, and printed as `Source: <abs>` and `Target: <abs>`. [BASELINE]
- CLI-9 `-c/--copy` selects copy mode; otherwise move mode. [BASELINE]
- CLI-10 `-e/--eject` MUST call eject on the resolved source after organizing finishes, in both move and copy mode, regardless of how many files transferred. [BASELINE] (see KD-7)
- CLI-11 Exit status is 0 on completion even if some files failed or were skipped; only CLI-6 exits non-zero. [BASELINE] (see KD-7)
- CLI-12 Mixing `-s` with a single positional: the positional fills the `source` slot, not `target`. See KD-3. [DEFECT]

### 3.2 Python API (`nef_file_manager.core`, re-exported from the package)

| Function | Contract |
|---|---|
| `organize_raw_files(from_folder: str, to_folder: str, copy_only: bool = False) -> None` | The full pipeline (section 4). |
| `get_batch_exif(file_paths: list[str]) -> dict[str, dict]` | One `exiftool` call; returns `{SourceFile: metadata}`; `{}` on empty input or any error. |
| `get_image_datetime(exif: dict) -> datetime \| None` | See DATE rules. |
| `create_folder(exif: dict, base_folder: str) -> tuple[str \| None, bool]` | Creates `<base>/<YYYY>/<YYYY-MM-DD>`; returns `(path, created_date_folder)` or `(None, False)` if no date. |
| `transfer_single_file(file_path: Path, to_image_folder: str, copy_only: bool = False) -> bool` | Moves/copies one file; True on success, never raises. |
| `get_mount_point(path: str) -> str \| None` | Walks up from the resolved path to the nearest mount point. |
| `eject_volume(path: str) -> None` | Ejects the volume if it is under `/Volumes/`. |

`__init__.py` exports the first five only (`__all__`); `get_mount_point` and `eject_volume` are importable from `core`. Package `__version__` is `"1.0.0"` (see KD-4).

## 4. Pipeline: `organize_raw_files`

Prints `Indexing files in <from> (Copy only: <bool>)`, then runs the phases below.

### 4.1 Discovery
- DISC-1 MUST walk `from_folder` recursively and collect **every** file (any extension, including hidden files). [BASELINE]
- DISC-2 MUST skip any directory whose path contains a component exactly equal to `_Rejected` (case-sensitive), including all its descendants. [BASELINE]
- DISC-3 If no files are found, MUST print `No files found to organize.` and return without a summary. [BASELINE]

### 4.2 Grouping
- GRP-1 Files MUST be grouped by key `(parent directory, stem)`, where stem is the filename without its last suffix. Grouping is case-sensitive: `E.NEF` and `e.jpg` are different groups. Groups never span directories. [BASELINE]
- GRP-2 Each group's **primary file** (the one whose EXIF is read) is chosen by exact-case suffix, in priority order: `.NEF`, `.nef`, `.JPG`, `.jpg`, `.HIF`, `.hif`, `.MOV`, `.mov`. First match wins. [BASELINE]
- GRP-3 A group with no primary file (e.g. `D.txt`, `G.jpeg`, `C.Nef`, `.DS_Store`, or a lone `B.xmp`) MUST be left untouched and not reported individually. [BASELINE]
- GRP-4 If no group has a primary file, MUST print `No RAW/Image files found in groups.` and return without a summary. [BASELINE]
- GRP-5 Non-image members of a group with a primary (e.g. `B.xmp` next to `B.NEF`) MUST travel with the group. Note `B.NEF.xmp` has stem `B.NEF` and therefore forms its own group (GRP-3). [BASELINE]

### 4.3 Metadata
- META-1 MUST read metadata for all primary files in a **single** `exiftool` invocation: `exiftool -j -CreateDate -DateTimeOriginal -ModifyDate <paths...>`. [BASELINE]
- META-2 Result is keyed by `SourceFile`; items lacking `SourceFile` are dropped. [BASELINE]
- META-3 Prints `Extracting metadata for <n> file groups...` before the call. [BASELINE]
- META-4 On any failure (exiftool missing, non-zero exit, bad JSON) MUST print `Error during batch metadata extraction: <err>` and return `{}`. Consequence: every group is skipped via XFER-1, and the run still ends with a summary showing 0 transferred. [BASELINE]
- META-5 `exiftool` exits non-zero for some warnings/errors on individual files; baseline treats this as total failure (`check=True`). [OPEN]

### 4.4 Date selection (`get_image_datetime`)
- DATE-1 Fields are tried in order `CreateDate`, `DateTimeOriginal`, `ModifyDate`; the first that is present **and parses** wins. An unparseable earlier field falls through to the next. [BASELINE]
- DATE-2 A value MAY be a list (first element used) or a string. Only the first 19 characters are parsed with format `%Y:%m:%d %H:%M:%S`; anything after (timezone, sub-seconds) is ignored. No timezone conversion. [BASELINE]
- DATE-3 If no field yields a valid datetime, return `None`. [BASELINE]
- Example: `{"CreateDate": "2023:01:15 10:30:00+02:00"}` -> `2023-01-15 10:30:00`.

### 4.5 Destination layout (`create_folder`)
- DEST-1 Folder is `<target>/<YYYY>/<YYYY-MM-DD>` using the capture datetime (camera local time). [BASELINE]
- DEST-2 Year and date folders MUST be created if absent, with parents. [BASELINE]
- DEST-3 Prints `Creating new folder: <path>` and reports `created=True` only when the **date** folder is newly made. Creating only the year folder does not count. [BASELINE]
- DEST-4 No date -> `(None, False)`, nothing created. [BASELINE]

### 4.6 Transfer
- XFER-1 If a group's primary has no metadata entry, MUST print `Could not get metadata for <path>` and skip the **whole** group. [BASELINE]
- XFER-2 If metadata exists but has no valid date, DEST-4 applies: the group is skipped **silently** (no message, not counted as transferred). [BASELINE] [OPEN: should warn]
- XFER-3 Otherwise ALL files in the group are transferred into the date folder, preserving filenames (no renaming, no subfolder structure kept). [BASELINE]
- XFER-4 Per file: print `Moving: <name> -> <dir>` or `Copying: <name> -> <dir>`. [BASELINE]
- XFER-5 Move mode MUST use `shutil.move` after clearing macOS file flags (`os.chflags(src, 0)`); copy mode MUST use `rsync -ah <src> <dest>` and leave the source in place. [BASELINE]
- XFER-6 If the destination file already exists it is **deleted first** (flags cleared), then replaced. There is no skip, rename, or compare. [BASELINE] [OPEN: overwrite intended?] (see KD-1, KD-2, KD-8)
- XFER-7 Any exception (including `rsync` non-zero exit) MUST be caught, printed as `Error transferring <name>: <err>`, and yield `False`; processing continues with the next file. [BASELINE]
- XFER-8 Empty source directories are left behind in move mode. [BASELINE]
- XFER-9 Files are processed sequentially; there is no concurrency. [BASELINE]

### 4.7 Summary and statistics
- OUT-1 After transfer, MUST print a block delimited by `====` lines titled `ORGANIZATION SUMMARY` containing: file groups processed (count of groups with a primary file, not groups successfully transferred), files copied/moved (count of successful per-file transfers), folders created (DEST-3 count), indexing/metadata/transfer phase durations (2 decimals), and total elapsed. [BASELINE]
- OUT-2 The verb is `copied` in copy mode, `moved` otherwise. [BASELINE]
- OUT-3 No summary is printed on the early-return paths DISC-3 and GRP-4. [BASELINE]

## 5. Eject

- EJ-1 `get_mount_point` MUST return the nearest ancestor (of the resolved path, inclusive) for which `os.path.ismount` is true, or `None`. [BASELINE]
- EJ-2 If no mount point: print `Could not find mount point for <path>` and do nothing else. [BASELINE]
- EJ-3 If the mount point does not start with `/Volumes/`: print `Path <path> is not on an external volume (Mount point: <mp>)` and do nothing else. [BASELINE]
- EJ-4 Otherwise print `Ejecting volume: <mp>` and run `diskutil eject <mp>`. Exit code 0 -> `Volume ejected successfully.`; otherwise `Failed to eject volume: <stderr>`. Never raises on diskutil failure. [BASELINE]

## 6. Safety properties

- SAFE-1 The tool MUST NOT delete or modify source files in copy mode. [BASELINE] (holds, except via KD-1)
- SAFE-2 The tool MUST NOT lose a file because of an error on a different file (XFER-7). [BASELINE]
- SAFE-3 Files in `_Rejected` folders MUST never be touched (DISC-2). [BASELINE]
- SAFE-4 The tool MUST NOT destroy the only copy of a file. **Not satisfied today**: see KD-1, KD-2, KD-8. [DEFECT]

## 7. Non-functional

- NFR-1 Metadata cost is one `exiftool` process per run, not per file (META-1). [BASELINE]
- NFR-2 Console output only; no log file, no machine-readable output, no `--dry-run`, no `--verbose/--quiet`. [BASELINE]
- NFR-3 Dependencies: standard library only (runtime). `pytest` is dev-only. [BASELINE]

## 8. Worked example

Source:
```
card/100NCD90/DSC_0001.NEF   (CreateDate 2023:07:15 10:00:00)
card/100NCD90/DSC_0001.JPG
card/100NCD90/DSC_0001.xmp
card/100NCD90/DSC_0002.MOV   (CreateDate 2023:07:16 09:00:00)
card/_Rejected/DSC_0003.NEF
card/notes.txt
```
`python -m nef_file_manager --copy card out` produces:
```
out/2023/2023-07-15/DSC_0001.NEF  DSC_0001.JPG  DSC_0001.xmp
out/2023/2023-07-16/DSC_0002.MOV
```
Summary: 2 groups, 4 files copied, 2 folders created. `_Rejected/DSC_0003.NEF` and `notes.txt` are untouched; the source is unchanged.

## 9. Known defects (verified against the baseline code)

| ID | Defect | Today | Desired (proposal) |
|---|---|---|---|
| KD-1 | **Data loss when source lies inside the target tree** (e.g. re-running on `out/2023/2023-07-15`). Dest == source, so XFER-6 deletes the file, then the move fails. Verified: file gone after the run. | Source file destroyed (move mode). Copy mode likewise unlinks dest==source before rsync. | Skip when `src.resolve() == dest.resolve()`; refuse when source is inside target. |
| KD-2 | **Silent overwrite on name collision** between different source dirs (`100/A.NEF`, `101/A.NEF` same day). Verified: only the last survives. | Later file replaces earlier; in move mode the earlier source is gone. | Detect and skip/rename/report. |
| KD-3 | `-s SRC TGT`: positional `TGT` lands in `source` slot, target silently falls back to default `~/Pictures/RAW`. Verified. | Files may go to an unintended folder. | Treat positionals as fill-the-gaps, or error on ambiguity. |
| KD-4 | Version mismatch: `__version__ = "1.0.0"` vs `pyproject` `0.1.0`. | Inconsistent. | Single source of truth. |
| KD-5 | `RE_IMAGE_EXT` is defined but unused; extension handling is exact-case and a fixed list. `.Nef`, `.jpeg`, `.heic`, `.ARW`, `.dng` are never primary; their groups stay behind silently. | Silent skips (GRP-3). | Decide the supported set; report skipped groups. |
| KD-6 | All primary paths go on one `exiftool` command line. A very large card may exceed the OS argument limit (not reproduced). | Would surface as META-4 total failure. | Use `-@ argfile` or chunk. |
| KD-7 | No success signal: `organize_raw_files` returns `None`, exit code is 0 even when transfers failed, and `--eject` proceeds regardless. In move mode with failures the card could be ejected with files unprocessed. | Eject after partial failure. | Return a result object; eject only if all succeeded. |
| KD-8 | Dest is deleted **before** the copy/move starts. A failing rsync (disk full, I/O error) loses the pre-existing dest file as well. | Pre-existing file lost on failure. | Transfer to temp name, then atomic replace. |
| KD-9 | Skipped groups for missing date (XFER-2) are not reported; user cannot tell why files remain. | Silent. | Print a warning per skipped group. |
| KD-10 | Hidden AppleDouble files (`._DSC_0001.NEF`, created on non-APFS cards) match GRP-2 and are treated as primaries; behavior untested. | Unknown. | Ignore dotfiles explicitly. |

## 10. Open questions for the owner

1. Is overwrite-on-collision (XFER-6) intentional (re-import of the same card)? Likely yes for same file, but not for different files (KD-2).
2. Should unsupported/unknown groups be reported (KD-5, KD-9)?
3. Should `exiftool` warnings be tolerated per file (META-5)?
4. Is Linux support ever wanted (ENV-4, `diskutil`)?
