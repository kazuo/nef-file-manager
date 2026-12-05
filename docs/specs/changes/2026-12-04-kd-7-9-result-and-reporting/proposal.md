# KD-7 + KD-9: no success signal; dateless groups skipped silently

- **Kind**: bug fix (KD-7, KD-9)
- **Status**: done (2026-12-04)
- **Affects**: `system/cli.md`, `system/transfer.md`, `system/overview.md`, `known-defects.md`

## Why

- **KD-7**: `organize_raw_files` returned `None`, the CLI always exited 0, and `--eject` ejected the card even when files failed to transfer. You could pull a card, format it, and lose files that never made it into the library.
- **KD-9**: a group whose metadata had no usable date was skipped with no message, so files stayed on the card with no explanation.

## What changes

- `transfer_single_file` returns `TransferOutcome.TRANSFERRED | SKIPPED | FAILED` instead of `True/False`, so "already at the destination" is no longer reported the same way as a failure.
- `organize_raw_files` returns an `OrganizeResult` (counts, the failed files, the groups without metadata or date, `complete`).
- **A run is complete** when no supported file was left behind. Things that make it incomplete: a failed transfer, a group without metadata, a group without a date, or a refused run (DISC-4). Things that don't: unsupported files, files already present, an empty card.
- CLI: an incomplete run exits **1**, and `--eject` prints `Not ejecting: <n> file(s) were not imported.` instead of ejecting.
- Dateless groups print `No capture date for <primary>, left in place`.
- The summary adds `Files already present`, `Files failed`, `Groups no metadata`, `Groups no date`, and a final `Result: complete` / `Result: INCOMPLETE (<n> file(s) not imported)`.

## Decisions

- One rule for exit code and eject, the same in move and copy mode. Ejecting deletes nothing, but it signals "done", and that is exactly when people format the card.
- Exit code 1 for incomplete, the same as for a bad source (CLI-6). Distinct codes weren't needed.
- Breaking change to the Python API return types (`transfer_single_file`, `organize_raw_files`). The CLI is the only known caller.

## Out of scope

- Retrying failed files.
- Making exiftool tolerate per-file errors (META-5): today a single unreadable file still sends every group to "no metadata", but at least that is now reported and blocks eject.
