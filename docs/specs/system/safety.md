# Safety properties

Baseline at commit `1f8a6df`. Conventions: `../README.md`.

## Requirements

- SAFE-1 The tool MUST NOT delete or modify source files in copy mode. [BASELINE]
- SAFE-2 The tool MUST NOT lose a file because of an error on a different file (XFER-7). [BASELINE]
- SAFE-3 Files in `_Rejected` folders MUST never be touched (DISC-2). [BASELINE]
- SAFE-4 The tool MUST NOT destroy the only copy of a file. [BASELINE] (satisfied since KD-1, KD-2, KD-8 were fixed 2026-12-04)

## Tests

| Req | Test case | Status |
|---|---|---|
| SAFE-1 | copy mode on a full tree: source tree byte-identical afterward (snapshot compare) | E (`tests/test_baseline_safety_nfr.py`) |
| SAFE-2 | one failing file does not stop or roll back others (XFER-7) | E (`tests/test_baseline_safety_nfr.py`) |
| SAFE-3 | `_Rejected` never touched in move and copy modes (DISC-2) | E (`tests/test_baseline_safety_nfr.py`, `tests/test_baseline_discovery.py`) |
| SAFE-4 | covered by `tests/test_kd1_source_target_overlap.py`, `tests/test_kd8_atomic_replace.py`, `tests/test_kd2_name_conflicts.py` | E |
