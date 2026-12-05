# Delta: META-5 + KD-6

## Modified

- `META-1` (in `system/metadata.md`): argv is `exiftool -j -CreateDate -DateTimeOriginal -ModifyDate -@ -`; paths are sent on stdin, newline-terminated, UTF-8.
- `META-4`: total failure only when exiftool cannot run or its stdout is not valid JSON.
- `META-5`: `[OPEN]` -> `[BASELINE]`. Non-zero exit with valid JSON: keep the entries and print each stderr line starting with `Error`/`Warning` as `exiftool: <line>`.

## Added

- `META-7`: a path containing `\n` MUST NOT be sent; print `Cannot read metadata for a path containing a newline: <repr>`. [BASELINE]

## Added after review (2026-12-04)

- `META-8`: send absolute paths and map results back to the caller's strings; an all-files-failed batch is reported per file, not as a total failure.

## Tests (`tests/test_meta5_kd6_exiftool.py`)

| Req | Test case | Status |
|---|---|---|
| META-1 | argv ends `-@ -`; stdin is the newline-terminated paths; UTF-8 | N |
| META-5 | exit 1 + valid JSON -> entries kept, `exiftool: Error ...` printed, no total-failure message | N |
| META-4 | empty or non-JSON stdout -> `{}` + total-failure message; exiftool missing -> same | N |
| META-7 | newline path skipped with message | N |
| META-5/KD-6 | real exiftool: good JPEG at a non-ASCII path, AppleDouble junk, 6,000 missing long paths (~1.3 MB) -> good date returned, junk without date, missing absent | I |
