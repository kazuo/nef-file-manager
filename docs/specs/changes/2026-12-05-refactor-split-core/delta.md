# Delta: refactor split core

## Requirements

None added, modified or removed.

## Modified (non-requirement)

- `system/overview.md`, Python API: document the module layout; every listed function remains importable from `nef_file_manager.core`.
- `testing.md`, principle 6: a behavior-preserving refactor may change test **patch targets** (which module a patch points at) but nothing else.

## Tests

No new tests. Existing suite is the proof; only patch targets change (invariant 3).
