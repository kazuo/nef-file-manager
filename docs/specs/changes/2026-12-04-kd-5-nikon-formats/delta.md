# Delta: KD-5 Nikon file types left on the card

## Modified

- `GRP-2` (in `system/discovery.md`): primary chosen by **case-insensitive** suffix in order `.nef`, `.jpg`, `.jpeg`, `.hif`, `.heif`, `.heic`, `.mov`, `.mp4`, `.nev`.
- `GRP-3`: a group with no primary is left untouched and **reported**: `Left in place (unsupported type): <path>` per non-hidden file, counted in `Unsupported groups`. Groups of only hidden files are not reported.
- `DATE-1` (in `system/metadata.md`): field order adds `FileModifyDate` last.
- `META-1`: exiftool receives only primaries that are not `.nev`; if none remain it is not called.
- `OUT-1` (in `system/transfer.md`): summary adds `Unsupported groups:` after `Groups renamed:`.

## Added

- `META-6` (in `system/metadata.md`): a `.nev` primary MUST NOT be passed to exiftool. Its metadata is `{"FileModifyDate": <file mtime, local time, %Y:%m:%d %H:%M:%S>}`, and the run prints `Using file modified time for <name>`. [BASELINE]
- Python API: `PRIMARY_EXTENSIONS`, `pick_primary(paths)`, `file_modify_date(path)` in `core`. `RE_IMAGE_EXT` removed.

## Tests (`tests/test_kd5_nikon_formats.py`)

| Req | Test case | Status |
|---|---|---|
| GRP-2 | each of `.NEF .nef .Nef .JPG .jpeg .HIF .heif .HEIC .MOV .MP4 .mp4` alone is transferred and sent to exiftool | N |
| GRP-2 | priority: nef > mp4, jpeg > heic, mov > mp4, mp4 > nev | N |
| META-6 | NEV + WAV dated by mtime (leap day 23:30), NEF in same run via exiftool; NEV not sent to exiftool; note printed | N |
| META-6 | only NEV files: exiftool gets an empty list | N |
| DATE-1 | `FileModifyDate` used only when no other field | N |
| GRP-3 | `notes.txt`, `B.ARW` reported and counted; `.DS_Store` not reported | N |
