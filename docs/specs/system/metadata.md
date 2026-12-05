# Metadata and date selection

Baseline at commit `1f8a6df`. Conventions: `../README.md`.

## Metadata (`get_batch_exif`)

- META-1 MUST read metadata for all primary files except `.nev` (META-6) in a **single** `exiftool` invocation: `exiftool -j -CreateDate -DateTimeOriginal -ModifyDate -@ -`, with the paths written to stdin one per line (UTF-8), so there is no command-line length limit. With no such files, exiftool is not called. [BASELINE] (fixed KD-6)
- META-2 Result is keyed by `SourceFile`; items lacking `SourceFile` are dropped. [BASELINE]
- META-3 Prints `Extracting metadata for <n> file groups...` before the call. [BASELINE]
- META-4 If exiftool cannot run (e.g. not installed) or its stdout is not valid JSON, MUST print `Error during batch metadata extraction: <err>` and return `{}`. Consequence: every group goes to XFER-1, and the run ends incomplete (OUT-4). [BASELINE]
- META-6 A `.nev` primary (N-RAW video, unreadable by exiftool 13.65) MUST NOT be passed to exiftool. Its metadata is `{"FileModifyDate": <file mtime in local time, %Y:%m:%d %H:%M:%S>}` and the run prints `Using file modified time for <name>`. [BASELINE] (fixed KD-5)
  - Why: dating NEV by file modified time is an owner decision (2026-12-04): the camera writes it in its local time, matching how photos are filed, except across a daylight-saving change on FAT/exFAT cards (KD-14, open). Caveat: a copy that reset timestamps before this tool ran gives the copy date.
- META-5 exiftool exits non-zero when any single file fails, but still reports the others. If stdout is valid JSON, its entries MUST be kept, and each stderr line starting with `Error` or `Warning` MUST be printed as `exiftool: <line>`. Failed files come back without dates (XFER-2) or are absent (XFER-1). [BASELINE] (resolved 2026-12-04)
  - Why: one unreadable file must not discard the whole run's metadata (proposed in the defect list, accepted by the owner 2026-12-04).
- META-8 Paths MUST be sent to exiftool as absolute paths (relative ones joined to the cwd without normalising, so `..` resolves through symlinks as the OS does), and results MUST be keyed by every caller string that named the file. In an `-@` list a line starting with `#` is a comment, leading spaces are trimmed and `-` starts an option; only relative paths can start that way. If stdout is empty and stderr has per-file errors (lines starting `Error` and ending ` - <sent path>`, matched on the whole path so names containing ` - ` work), those are printed as `exiftool:` lines and `{}` is returned without the total-failure message. [BASELINE] (review 2026-12-04)
- META-7 A path containing a newline MUST NOT be sent to exiftool; print `Cannot read metadata for a path containing a newline: <repr>` (the group then falls under XFER-1). [BASELINE]

## Date selection (`get_image_datetime`)

- DATE-1 Fields are tried in order `CreateDate`, `DateTimeOriginal`, `ModifyDate`, `FileModifyDate` (only ever set by META-6); the first that is present **and parses** wins. An unparseable earlier field falls through to the next. [BASELINE]
- DATE-2 A value MAY be a list (first element used; an empty list falls through, KD-13) or a string. Only the first 19 characters are parsed with format `%Y:%m:%d %H:%M:%S`; anything after (timezone, sub-seconds) is ignored. No timezone conversion. [BASELINE]
- DATE-3 If no field yields a valid datetime, return `None`. [BASELINE]
- Example: `{"CreateDate": "2023:01:15 10:30:00+02:00"}` -> `2023-01-15 10:30:00`.

## Tests

| Req | Test case | Status |
|---|---|---|
| META-1 | one `subprocess.run` call; argv ends `-@ -`; stdin is the newline-terminated paths, UTF-8 | E (`tests/test_meta5_kd6_exiftool.py`) |
| META-1 | empty list -> `{}` and `subprocess.run` not called | E (`tests/test_baseline_metadata.py`) |
| META-2 | result keyed by `SourceFile`; item without it dropped | E (`tests/test_baseline_metadata.py` + existing) |
| META-3 | message printed with group count | E (`tests/test_baseline_metadata.py`) |
| META-4 | empty or non-JSON stdout, exiftool missing -> `{}` + printed error | E (`tests/test_meta5_kd6_exiftool.py`) |
| META-4 | full pipeline after total failure: summary, 0 transferred, all files left, incomplete | E (`tests/test_baseline_metadata.py`) |
| META-6 | NEV (+WAV companion) dated by mtime and not sent to exiftool, NEF in the same run via exiftool; only-NEV run sends exiftool nothing | E (`tests/test_kd5_nikon_formats.py`) |
| DATE-1 | `FileModifyDate` used only when no other field present | E (`tests/test_kd5_nikon_formats.py`) |
| META-5 | exit 1 with valid JSON -> entries kept, `exiftool:` lines printed | E (`tests/test_meta5_kd6_exiftool.py`) |
| META-5/KD-6 | real exiftool: non-ASCII path, AppleDouble junk, 6,000 long missing paths (~1.3 MB on stdin) | I (`tests/test_meta5_kd6_exiftool.py`) |
| META-8 | relative ` lead`, `#hash`, `-ver` paths read correctly and keyed by caller strings; `link/../A.JPG` through a symlink and duplicate spellings each get the result; missing `no - such.NEF` reported per file; every file failing -> per-file `exiftool: Error` lines, no total-failure message (real exiftool) | I (`tests/test_meta5_kd6_exiftool.py`) |
| META-7 | path with newline not sent, message printed | E (`tests/test_meta5_kd6_exiftool.py`) |
| META | real `exiftool` on a generated JPEG with known `CreateDate` returns matching `SourceFile` key and date | I (`tests/test_baseline_metadata.py`) |
| DATE-1 | CreateDate wins when all three present and differ | E (`tests/test_baseline_metadata.py`) |
| DATE-1 | fallback to `DateTimeOriginal` | E (`test_get_image_datetime_fallback`) |
| DATE-1 | invalid `CreateDate` + valid `ModifyDate` -> ModifyDate used | E (`tests/test_baseline_metadata.py`) |
| DATE-1 | `{}`/only unrelated keys -> `None` | E (`tests/test_baseline_metadata.py`) |
| DATE-2 | list value uses first element; `+02:00` suffix and `.123` sub-seconds ignored; value shorter than 19 chars -> `None`; non-string (`None`, int) -> falls through without raising | E (`tests/test_baseline_metadata.py`) |
| DATE-2 | empty list falls through to the next field / `None` | E (`tests/test_kd12_kd13.py`) |
| DATE-3 | all invalid -> `None` (`0000:00:00 00:00:00`, `"invalid format"`) | E (`tests/test_baseline_metadata.py` + existing) |
| basic | valid CreateDate | E (`test_get_image_datetime_valid`) |
