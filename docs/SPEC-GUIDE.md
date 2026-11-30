# How specs are written in this project

This guide defines what a "spec" is here, so that `SPEC.md` and `TEST-SPEC.md` (and any future ones) stay consistent.

## Documents

| File | Answers | Audience |
|---|---|---|
| `docs/SPEC.md` | **What** the system must do (observable behavior, contracts, constraints) | Anyone changing behavior |
| `docs/TEST-SPEC.md` | **How we prove it**: every requirement mapped to test cases, layers, fixtures, gaps | Anyone writing or reviewing tests |
| `docs/SPEC-GUIDE.md` | The rules below | Spec authors |

Rule of thumb: if a statement describes behavior a user or caller could observe, it goes in the spec. If it describes how code is organized, it does not (that belongs in code or a design note).

## Rules for requirements

1. **One behavior per requirement**, with a stable ID like `XFER-3`. IDs are never reused or renumbered; retired requirements are marked `(removed)`.
2. **Use RFC 2119 keywords**: MUST / MUST NOT (required), SHOULD (expected unless good reason), MAY (optional).
3. **Observable and testable.** Each requirement is phrased so a test can pass or fail it. "Fast" or "robust" is not a requirement; "MUST NOT call exiftool more than once per run" is.
4. **Describe behavior, not implementation.** Name functions only when they are the public contract (see SPEC.md section 3).
5. **Concrete examples** (input -> output) for anything involving formats, naming, or ordering.
6. **Every requirement appears in `TEST-SPEC.md`**, either with test cases or as an explicit gap. A requirement with no test is a bug in the spec set.

## Baseline vs. intended behavior

This first version is a **baseline (characterization) spec**: it records what the code does today, so refactoring can be done safely.

- `[BASELINE]` requirement: current behavior, intended to be kept.
- `[DEFECT]` (listed as `KD-n` in SPEC.md section 9): current behavior that is wrong or dangerous. It is described as it behaves today, plus the desired behavior. Its test is a *characterization test* that pins today's behavior and is marked so it flips when the defect is fixed.
- `[OPEN]` question: unclear whether the behavior is intended. Needs an owner decision; do not change it silently.

When a defect is fixed: update the requirement, change its tag to `[BASELINE]`, update the test, and leave the `KD-n` entry in place, marked fixed with the date.

## Change process

Behavior change = spec change first (same PR), then tests, then code. A PR that changes behavior without touching `SPEC.md` is incomplete.
