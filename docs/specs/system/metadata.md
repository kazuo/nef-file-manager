# Metadata and date selection

Baseline at commit `1f8a6df`. Conventions: `../README.md`.

## Metadata (`get_batch_exif`)

- META-1 MUST read metadata for all primary files except `.nev` (META-6) in a **single** `exiftool` invocation: `exiftool -j -CreateDate -DateTimeOriginal -ModifyDate <paths...>`. With no such files, exiftool is not called. [BASELINE]
- META-2 Result is keyed by `SourceFile`; items lacking `SourceFile` are dropped. [BASELINE]
- META-3 Prints `Extracting metadata for <n> file groups...` before the call. [BASELINE]
- META-4 On any failure (exiftool missing, non-zero exit, bad JSON) MUST print `Error during batch metadata extraction: <err>` and return `{}`. Consequence: every group is skipped via XFER-1, and the run still ends with a summary showing 0 transferred. [BASELINE]
- META-6 A `.nev` primary (N-RAW video, unreadable by exiftool 13.65) MUST NOT be passed to exiftool. Its metadata is `{"FileModifyDate": <file mtime in local time, %Y:%m:%d %H:%M:%S>}` and the run prints `Using file modified time for <name>`. [BASELINE] (fixed KD-5)
- META-5 `exiftool` exits non-zero for some warnings/errors on individual files; baseline treats this as total failure (`check=True`). [OPEN]

## Date selection (`get_image_datetime`)

- DATE-1 Fields are tried in order `CreateDate`, `DateTimeOriginal`, `ModifyDate`, `FileModifyDate` (only ever set by META-6); the first that is present **and parses** wins. An unparseable earlier field falls through to the next. [BASELINE]
- DATE-2 A value MAY be a list (first element used) or a string. Only the first 19 characters are parsed with format `%Y:%m:%d %H:%M:%S`; anything after (timezone, sub-seconds) is ignored. No timezone conversion. [BASELINE]
- DATE-3 If no field yields a valid datetime, return `None`. [BASELINE]
- Example: `{"CreateDate": "2023:01:15 10:30:00+02:00"}` -> `2023-01-15 10:30:00`.

## Tests

| Req | Test case | Status |
|---|---|---|
| META-1 | one `subprocess.run` call; argv is `['exiftool','-j','-CreateDate','-DateTimeOriginal','-ModifyDate', *paths]` | N (existing success test checks result only) |
| META-1 | empty list -> `{}` and `subprocess.run` not called | N |
| META-2 | result keyed by `SourceFile`; item without it dropped | E partial (`test_get_batch_exif_success`); add dropped-item case |
| META-3 | message printed with group count | N |
| META-4 | `CalledProcessError`, `FileNotFoundError`, invalid JSON each -> `{}` and printed error; full pipeline then prints summary with 0 transferred and leaves all files | N |
| META-6 | NEV (+WAV companion) dated by mtime and not sent to exiftool, NEF in the same run via exiftool; only-NEV run sends exiftool nothing | E (`tests/test_kd5_nikon_formats.py`) |
| DATE-1 | `FileModifyDate` used only when no other field present | E (`tests/test_kd5_nikon_formats.py`) |
| META-5 | exiftool exit code 1 with partial valid stdout -> currently `{}` | N, OPEN |
| META | real `exiftool` on a generated JPEG with known `CreateDate` returns matching `SourceFile` key and date | I |
| DATE-1 | CreateDate wins when all three present and differ | N |
| DATE-1 | fallback to `DateTimeOriginal` | E (`test_get_image_datetime_fallback`) |
| DATE-1 | invalid `CreateDate` + valid `ModifyDate` -> ModifyDate used | N |
| DATE-1 | `{}`/only unrelated keys -> `None` | N |
| DATE-2 | list value uses first element; `+02:00` suffix and `.123` sub-seconds ignored; value shorter than 19 chars -> `None`; non-string (`None`, int) -> falls through without raising | N |
| DATE-3 | all invalid -> `None` (`0000:00:00 00:00:00`, `"invalid format"`) | E partial (`test_get_image_datetime_invalid`) + N |
| basic | valid CreateDate | E (`test_get_image_datetime_valid`) |
