# Baseline test suite

- **Kind**: tests (no behavior change)
- **Status**: done (2026-12-05)
- **Affects**: every `system/*.md` test table, `testing.md`, `known-defects.md`; `pyproject.toml` (markers, coverage); `uv.lock` (`pytest-cov`)

## Why

`testing.md` planned about 50 tests and five end-to-end scenarios as the safety net before any refactoring. The defect fixes covered the risky paths; this adds the rest, so every requirement in `system/` has a test.

## What changes

- One test file per area: `tests/test_baseline_{cli,discovery,metadata,transfer,eject,safety_nfr}.py`, plus `tests/test_e2e.py` (E2E-1 to E2E-5).
- Shared fixtures in `tests/conftest.py`: `tree_bytes`, `fixed_clock`, `run_cli`, `dated_jpeg`, and `fake_exif(date_by_content=...)`.
- Markers registered in `pyproject.toml` (`integration`, `known_defect`). Tests that run real exiftool/uv are marked `integration`, so `pytest -m "not integration"` runs without them.
- Coverage: `pytest-cov` added as a dev dependency; `uv run pytest --cov` fails below 95% (exit criterion 4).
- Replaced the last two mock-heavy tests from `testing.md` section "Plan for existing tests": `test_create_folder` and `test_main_source_not_found_with_repr`.

## Decisions

- E2E-4 injects its transfer failure with a really unreadable file (rsync fails) instead of patching `shutil`, to meet exit criterion 3.
- The total elapsed time ignores `fixed_clock` (it is captured with the real clock); this is baseline behavior and only its format is checked. (The summary column misalignment noticed here was then fixed separately: `changes/2026-12-05-summary-alignment`.)
- KD-14 (open) has no characterization test: it needs a FAT/exFAT volume with a DST-crossing timestamp. Recorded as a gap.
