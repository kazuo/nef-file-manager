# Refactor: split core.py by spec area

- **Kind**: refactor (no behavior change)
- **Status**: done (2026-12-05)
- **Affects**: `nef_file_manager/` layout; `system/overview.md` (Python API section); `testing.md` (principle 6); test patch targets only

## Why

`core.py` is 533 lines covering six concerns (discovery, metadata, naming, transfer, result/summary, volume), and `organize_raw_files` is a 139-line function doing every phase inline. With the baseline suite in place (testing.md exit criteria met), it can be restructured safely so each part maps to one spec area and can be read and changed on its own.

## What changes

New modules, one per spec area; code is moved, not rewritten:

| Module | Contents | Spec area |
|---|---|---|
| `media.py` | `PRIMARY_EXTENSIONS`, `MTIME_DATED_EXTENSIONS`, `pick_primary` | GRP-2 |
| `discovery.py` | overlap check (`overlap_error`), walking the source and grouping by `(dir, stem)` | DISC, GRP |
| `metadata.py` | `get_batch_exif`, `get_image_datetime`, `file_modify_date`, reading a run's metadata | META, DATE |
| `layout.py` | `create_folder`, `free_group_stem` and its capture-time cache | DEST, XFER-12/13 |
| `transfer.py` | `TransferOutcome`, `transfer_single_file` | XFER |
| `result.py` | `OrganizeResult`, summary printing | OUT |
| `volume.py` | `get_mount_point`, `eject_volume` | EJ |
| `core.py` | `organize_raw_files`, split into one function per phase; re-exports every public name above | pipeline |

Also:
- `__main__.py`: argument resolution (flags/positionals, defaults, trailing-space fallback) moves into its own function; `main()` keeps the same steps and output.
- Small cleanups: remove the unused `import re`; no other changes to messages, ordering or return values.

## Invariants

1. **No behavior change.** Every requirement in `system/` stays as written. Console output (text and order), return values, exit codes, files on disk are identical.
2. **Public API unchanged.** Every name importable from `nef_file_manager` and `nef_file_manager.core` today stays importable from there (`core` re-exports).
3. **Tests: patch-target edits only** (owner decision, 2026-12-05). A test may change which module a `monkeypatch`/`patch` points at (for example `core.get_batch_exif` -> `metadata.get_batch_exif`), nothing else: no assertion, expected value, fixture logic or test removal. Checked mechanically: `git diff -w main -- tests` contains only patch-target lines.
4. Cross-module calls go through the module (`metadata.get_batch_exif(...)`, not `from .metadata import get_batch_exif`), so a test patching a function in its home module affects every caller. Exception: `__main__` keeps `from .core import ...`, because those names are the CLI's patch points (tests patch `cli.organize_raw_files` and `cli.eject_volume`).

## Done when

- `uv run --frozen pytest --strict-markers --cov` passes (205 tests), coverage >= 95% as enforced.
- Invariant 3 check passes.
- A real CLI run (copy mode, exiftool + rsync) on the same input produces byte-identical stdout (apart from timings) and the same tree before and after.
- Independent review agrees.

## Out of scope

- Any behavior change, including the known `start_time` clock quirk in tests and open defect KD-14.
- Renaming public functions or changing signatures.
- Type-hint modernisation or formatting-only churn.

## Result

- `core.py` 533 -> 135 lines; `organize_raw_files` 139 -> 45 lines; seven new modules of 20-130 lines each.
- Walking/grouping went to `discovery.index_groups` and a run's metadata read to `metadata.read_run_metadata` (both moved verbatim from `organize_raw_files`).
- Tests: 37 lines in 8 files changed, all patch targets or the imports they need (checked with `git diff -w`).
- Verified against main with real exiftool/rsync: same output for a varied card (first run and re-run), same exit codes, byte-identical tree; and 7 CLI edge cases give identical output and exit codes.
- Found on the way: in `layout._capture_time` a local variable named `media` would have shadowed the new `media` module; caught by the KD-2 tests, renamed.
