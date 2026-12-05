# Safety properties

Baseline at commit `1f8a6df`. Conventions: `../README.md`.

## Requirements

- SAFE-1 The tool MUST NOT delete or modify source files in copy mode. [BASELINE]
- SAFE-2 The tool MUST NOT lose a file because of an error on a different file (XFER-7). [BASELINE]
- SAFE-3 Files in `_Rejected` folders MUST never be touched (DISC-2). [BASELINE]
- SAFE-4 The tool MUST NOT destroy the only copy of a file. **Not satisfied today**: see KD-2. [DEFECT] (KD-1 and KD-8 fixed 2026-12-04)

## Tests

| Req | Test case | Status |
|---|---|---|
| SAFE-1 | copy mode on a full tree: source tree byte-identical afterward (snapshot compare) | N |
| SAFE-2 | one failing file does not stop or roll back others (XFER-7) | N |
| SAFE-3 | `_Rejected` never touched in move and copy modes (DISC-2) | N |
| SAFE-4 | expected-failing: `xfail(strict=True)` tests asserting desired behavior for KD-2 (KD-1 and KD-8 done: real tests in `tests/test_kd1_source_target_overlap.py`, `tests/test_kd8_atomic_replace.py`). They give a ready-made definition of done for the fixes | N |
