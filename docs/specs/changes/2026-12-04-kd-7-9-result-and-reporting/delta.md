# Delta: KD-7 + KD-9

## Modified

- `CLI-10` (in `system/cli.md`): `-e` ejects only if the run is complete (OUT-4); otherwise prints `Not ejecting: <n> file(s) were not imported.`.
- `CLI-11`: exit status 1 if the run is incomplete (OUT-4), else 0.
- `XFER-2` (in `system/transfer.md`): a dateless group MUST print `No capture date for <primary>, left in place`, and its files count as not imported.
- `XFER-1`: the group's files count as not imported.
- `XFER-7`, `XFER-10`, `XFER-14`: return values become `TransferOutcome.FAILED` / `SKIPPED` / `SKIPPED`.
- `OUT-1`: summary adds `Files already present`, `Files failed`, `Groups no metadata`, `Groups no date`, then a `Result:` line (OUT-4).
- Python API (in `system/overview.md`): `organize_raw_files(...) -> OrganizeResult`; `transfer_single_file(...) -> TransferOutcome`.

## Added

- `OUT-4` (in `system/transfer.md`): `organize_raw_files` MUST return an `OrganizeResult`. `complete` is true iff the run was not refused and `files_not_imported == 0`, where files not imported = failed files + all files of groups without metadata or date. Unsupported groups and already-present files do not count. The summary ends with `Result: complete` or `Result: INCOMPLETE (<n> file(s) not imported)`. Early returns (DISC-3, GRP-4) return a complete result; DISC-4 returns `refused=True`. [BASELINE]

## Added after review (2026-12-04)

- `OUT-5`: per-group errors are caught and counted, never raised, so the summary, `Result:` line, exit code and eject decision always happen. Previously an unwritable target produced a traceback (exit 1 and no eject by accident, but no summary and no result for API callers).

## Tests (`tests/test_kd7_kd9_result.py`)

| Req | Test case | Status |
|---|---|---|
| XFER-7/10/14 | outcomes: transferred, skipped (identical / onto itself), failed | N |
| OUT-4 | complete run; re-run counts already present; empty card and unsupported-only card are complete; refused run is not complete | N |
| OUT-4 | one failed move -> incomplete, `files_failed`, summary `Files failed` and `INCOMPLETE` line | N |
| XFER-1 | group without metadata -> incomplete, all its files counted | N |
| XFER-2 | dateless group: left in place, message, counted, incomplete | N |
| CLI-10/11 | incomplete -> exit 1, no eject, message; incomplete without `-e` -> exit 1; complete -> eject called, exit 0 | N |
