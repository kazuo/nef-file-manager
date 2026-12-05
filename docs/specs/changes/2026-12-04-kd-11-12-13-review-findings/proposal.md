# KD-11, KD-12, KD-13: baseline defects found in code review

- **Kind**: bug fix (KD-11, KD-12, KD-13); records KD-14 (open)
- **Status**: done (2026-12-04) for KD-11 to KD-13; KD-14 open
- **Affects**: `system/cli.md`, `system/metadata.md`, `system/transfer.md`, `known-defects.md`

## Why

The independent reviews of PRs #1 and #2 found defects that were already in the baseline code but missing from the spec:

- **KD-11**: an unexpected error while placing a group (unwritable target, file vanishing mid-run) escaped as a traceback: no summary, no result. Fixed by OUT-5 (commit "fix(KD-7, review): per-group errors are counted, never raised").
- **KD-12**: with no source given and `~/Pictures/Nikon Transfer 2` missing, the trailing-space fallback (CLI-5) tried `Path("" + " ")`, a folder named `" "` in the current directory, and used it if present.
- **KD-13**: `get_image_datetime({"CreateDate": []})` raised `IndexError` instead of falling through to the next field.
- **KD-14** (open): NEV dates from file mtime can be one hour late in summer (see `known-defects.md`).

## What changes

- KD-12: the trailing-space fallback only applies to a source the user supplied.
- KD-13: an empty list value falls through to the next date field like any unparseable value.
