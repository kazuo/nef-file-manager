# Test strategy

How we prove the requirements in `system/`. Per-requirement test cases live next to the requirements in each `system/` file; this file covers what is shared.

## Layers

| Layer | Marker | What it uses | Purpose |
|---|---|---|---|
| **Unit** | (none) | Pure functions, `monkeypatch`/`mock` for subprocess | Fast, logic-level (DATE, GRP, EJ) |
| **Filesystem** | (none) | Real files in `tmp_path`; `get_batch_exif` replaced by a fake | The pipeline's real behavior with no mocks of `Path`/`shutil` |
| **CLI** | (none) | `main()` driven via `monkeypatch.setattr(sys, "argv", ...)`, real `tmp_path` dirs, `organize_raw_files`/`eject_volume` stubbed | Argument handling and exit codes |
| **Integration** | `@pytest.mark.integration` | Real `exiftool` and `rsync` on generated files; skipped if the tools are absent | Contract with external tools |
| **Characterization of defects** | `@pytest.mark.known_defect("KD-n")` | As needed | Pin buggy behavior; flips when fixed |

Register markers in `pyproject.toml` (`[tool.pytest.ini_options] markers = [...]`); default run excludes nothing, CI MAY add `-m "not integration"`. Run with coverage: `uv run pytest --cov` (fails below 95%).

## Principles

1. **Prefer real filesystem over mocking `Path`.** Existing tests patch `Path.exists`/`Path.mkdir`/`Path.resolve`, which tests the mocks more than the code and breaks under refactoring. New tests use `tmp_path`. Existing mock-heavy tests are to be replaced (see below).
2. **Assert on outcomes** (files on disk, return values, exit code), then on output text only where a spec pins the message.
3. **Output assertions use `capsys`**, not patching `print`.
4. **No test may touch the real home directory, `/Volumes`, or run a real `diskutil`.** Patch `Path.home` for default-folder tests; patch `subprocess.run` for eject.
5. **Characterization tests for defects assert today's behavior** and carry the marker. When a defect is fixed, the test is rewritten to assert the desired behavior (see `README.md`, change workflow).
6. **Behavior-preserving refactors must not require editing tests** except those for `KD` items or marked `[OPEN]`, and except **patch targets**: a refactor that moves code may change which module a `monkeypatch`/`patch` points at, and nothing else (no assertion, expected value or fixture logic). Check with `git diff -w main -- tests`.

## Shared fixtures (`tests/conftest.py`)

- `make_tree(root, spec)`: create files from a list of relative paths (content = the relative path, so contents are traceable). Returns `root`.
- `fake_exif(date_by_stem=None, default="2023:07:15 10:00:00")`: returns a replacement for `get_batch_exif` mapping each requested path to `{"CreateDate": ...}`; unknown stems can map to `None` (omitted) or `{}` (no date).
- `tree_listing(root)`: sorted relative file paths, for whole-tree assertions.
- `fixed_clock`: patches `time.time` where timing output is asserted. The total elapsed time is captured with the real clock, so only its format is checked.

## End-to-end scenarios (filesystem layer)

These use the worked example in `system/overview.md` and are the main refactoring safety net.

1. **E2E-1 happy path, move**: spec example; assert exact resulting tree (both source and target) and summary numbers.
2. **E2E-2 happy path, copy**: same input; source unchanged, target identical to E2E-1.
3. **E2E-3 re-run idempotency (copy)**: run twice; second run gives the same target tree, no errors, `folders created: 0`.
4. **E2E-4 mixed failures**: one group without date, one without metadata, one with failing transfer (a really unreadable file, so rsync fails; no patching, to meet exit criterion 3); remaining groups complete; summary numbers match.
5. **E2E-5 integration**: generate real JPEGs, set `CreateDate` with `exiftool`, run the true pipeline with real rsync, assert layout.

## Test data

- Generated in `tmp_path`; no committed binaries. Integration JPEGs are produced with a minimal valid JPEG byte string plus `exiftool -CreateDate=...` (skip if unavailable).
- Dates to include: normal day, midnight boundary (`2023:12:31 23:59:59`, `2024:01:01 00:00:00`), single-digit month/day, leap day `2024:02:29`, timezone-suffixed value, list-valued value.

## Plan for existing tests

| Test | Action |
|---|---|
| `test_get_batch_exif_success` | Keep; extend (dropped item). argv/stdin covered in `tests/test_meta5_kd6_exiftool.py` |
| `test_get_image_datetime_valid/fallback/invalid` | Keep |
| `test_create_folder` | **Done (baseline suite)**. Replaced by real-fs tests in `tests/test_baseline_transfer.py` |
| `test_transfer_single_file_move` | **Done (KD-8)**. Real-fs version |
| `test_transfer_single_file_copy_rsync` | **Done (KD-8)**. Unit test of argv; real-rsync companions in `tests/test_kd8_atomic_replace.py` |
| `test_get_mount_point`, `test_eject_volume_success` | Keep; extend |
| `test_main_source_not_found_with_repr` | **Done (baseline suite)**. Replaced by `test_missing_source_exits_1_and_touches_nothing` in `tests/test_baseline_cli.py` |
| `test_main_source_with_trailing_space_fallback`, `test_main_source_without_strip` | **Done (KD-1)**. Replaced with real directories (they patch `Path.exists`/`resolve` with a call-order-dependent `side_effect`, brittle under refactor) |

## Exit criteria for the baseline

Status (2026-12-05, PR #3): 1-4 are met. Coverage is 98% for `core.py` and `__main__.py` and is enforced by `uv run pytest --cov`. Refactoring may start.

1. Every requirement ID in `system/` has at least one test (or an explicit "gap" row).
2. All open `KD-n` have a marked characterization test. (KD-1/2/8 are fixed and have desired-behavior tests.)
3. E2E-1 to E2E-4 pass without mocking `Path`, `shutil`, or `os`.
4. Line coverage of `core.py` and `__main__.py` >= 95% (`pytest --cov`; add `pytest-cov` to the dev group). Branch coverage reported, not gated.
5. Only after 1-4 are met does refactoring start. Bug fixes (each with a change folder) may proceed earlier, each with its own tests. Open `[OPEN]` items need an owner decision first or remain pinned as-is.

## Suggested order of work

All six steps are done (2026-12-05).

1. `conftest.py` fixtures + marker registration.
2. Pure-logic tests (DATE, GRP via the pipeline, EJ).
3. Filesystem pipeline tests and E2E-1 to E2E-4.
4. CLI tests (replace the three mock-heavy ones).
5. Defect characterization + strict-xfail tests.
6. Integration tests with real `exiftool`/`rsync`.
