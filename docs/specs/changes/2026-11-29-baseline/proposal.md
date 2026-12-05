# Baseline (characterization) spec

- **Kind**: baseline
- **Status**: done (2026-11-29)
- **Affects**: all of `system/`, `testing.md`, `known-defects.md`

## Why

Record what the code does today, at commit `1f8a6df`, so later refactors and fixes can be done safely and checked against a fixed reference.

## What changes

No behavior change. Wrote down current behavior as `[BASELINE]` requirements, pinned wrong or dangerous behavior as `[DEFECT]` (KD-1 to KD-10), and flagged unclear behavior as `[OPEN]`.

On 2026-12-04 the original single-file `SPEC.md` / `TEST-SPEC.md` were split into `system/` area files and this change-folder layout. Content and IDs were unchanged.
