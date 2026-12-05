# KD-8: existing destination lost when a transfer fails

- **Kind**: bug fix (KD-8)
- **Status**: done (2026-12-04)
- **Affects**: `system/transfer.md`, `system/safety.md`, `known-defects.md`

## Why

`transfer_single_file` deleted an existing destination file *before* copying or moving. If rsync or the move then failed (disk full, I/O error, card pulled), the old destination file was gone and the new one never arrived.

## What changes

The file is written to a hidden temp name in the destination folder, `.<name>.partial`, and then renamed over the destination with `os.replace` (atomic on the same filesystem). The existing destination is only replaced once the new file is complete.

- Failure before the rename: the existing destination is untouched, the source is untouched, and the partial temp file is removed.
- Success: same result as before (destination replaced; source removed in move mode).

## Decisions

- The temp file goes in the destination folder (not `/tmp`) so the final rename stays on one filesystem and is atomic.
- After a failure, the temp file is deleted only if the source still exists. If a move had already removed the source, the temp file is the only copy and is left in place.
- Locked (`uchg`) destinations are still replaced: flags are cleared just before the rename, as before.

## Out of scope

- Whether overwriting a *different* file is correct at all (KD-2).
- Checksum verification of the copy.
