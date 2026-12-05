# Delta: KD-8 existing destination lost when a transfer fails

## Added

- `XFER-11` (in `system/transfer.md`) The new file MUST be written to `<dest_dir>/.<name>.partial` and then renamed over `<dest_dir>/<name>` with `os.replace`. An existing destination MUST remain intact until that rename. On failure, the temp file MUST be removed if the source still exists, and kept otherwise. [BASELINE]

## Changed after review (2026-12-04)

- Temp name is unique per transfer: `.<name>.<8 hex>.partial` (a fixed name let a later transfer overwrite a kept only-copy, and rsync's quick check could promote a stale temp).
- When the temp is kept as the only copy, print `Only copy of <name> kept at <temp>`.
- Failing to remove the temp is printed, never raised.

## Modified

- `XFER-5`: copy mode runs `rsync -ah <src> <dest_dir>/.<name>.partial` (was `<dest>`); move mode moves to the temp name. Both then follow XFER-11.
- `XFER-6`: an existing destination is no longer "deleted first"; it is replaced by the rename in XFER-11 (flags cleared just before).
- `SAFE-4`: KD-8 removed from the list of violations.

## Tests (`tests/test_kd8_atomic_replace.py`)

| Req | Test case | Status |
|---|---|---|
| XFER-11 | copy: rsync writes partial temp then fails -> dest keeps old content, source intact, no temp left | N |
| XFER-11 | move: `shutil.move` writes partial temp then fails -> same | N |
| XFER-6 | success replaces existing dest (move and copy), real rsync; no temp left | N |
| XFER-6 | success with no existing dest (move and copy) | N |
| XFER-6 | locked (`UF_IMMUTABLE`) dest is replaced (move and copy) | N |
| XFER-5 | unit: rsync argv targets the temp name; `os.replace(temp, dest)` called | N (rewrite of `test_transfer_single_file_copy_rsync`) |
| XFER-5 | real fs move: source gone, dest content, `chflags(src, 0)` called | N (rewrite of `test_transfer_single_file_move`) |
