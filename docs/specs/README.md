# Specs

How behavior is specified in this project, and where to find it.

## Layout

```
docs/specs/
  README.md            this guide (rules + index)
  testing.md           test strategy, layers, fixtures, E2E scenarios, exit criteria
  known-defects.md     backlog of verified defects (KD-n) and open questions
  system/              CURRENT behavior, one file per area (requirements + their tests)
    overview.md        purpose, environment, Python API, non-functional, worked example
    cli.md             command-line interface
    discovery.md       finding and grouping files
    metadata.md        exiftool call and date selection
    transfer.md        destination layout, move/copy, summary output
    eject.md           volume eject
    safety.md          cross-cutting safety properties
  changes/             one folder per feature or bug fix
    _template/         copy this to start a change
    YYYY-MM-DD-<slug>/
      proposal.md      why, scope, decisions, status
      delta.md         requirement changes (added/modified/removed) + test cases
```

Two layers, on purpose:

- **`system/` is the source of truth for how the tool behaves today.** Read it to understand the system. Each file is small and self-contained: its requirements and the tests that prove them sit together.
- **`changes/` records how it got that way.** Each feature or bug fix gets its own folder describing only what it changes. When the change ships, its delta is merged into `system/`.

## Change workflow

1. **Start**: copy `changes/_template/` to `changes/YYYY-MM-DD-<slug>/` (date the work starts; slug is short kebab-case, e.g. `2026-12-05-kd-1-source-inside-target`). For a defect fix, put the `KD-n` in the slug and link the folder from `known-defects.md`.
2. **Specify**: fill `proposal.md` (status `draft`) and `delta.md`. Resolve open decisions with the owner; status becomes `accepted`.
3. **Test first**: write the tests listed in `delta.md`. For defect fixes, the desired-behavior test fails (or is `xfail(strict=True)`) before the fix.
4. **Implement**: status `in-progress`. Code until the delta's tests pass.
5. **Merge the delta** (same PR): apply every added/modified/removed requirement and test row to the matching `system/` file. For a defect: retag `[DEFECT]` -> `[BASELINE]`, and mark the KD row fixed with the date and a link to the change folder. Set status `done`.

Change folders are never deleted; they are the history. A PR that changes behavior without a change folder and an updated `system/` file is incomplete.

## Rules for requirements

1. **One behavior per requirement**, with a stable ID like `XFER-3`. IDs are never reused or renumbered; retired requirements are marked `(removed)` and kept.
2. **New area, new prefix.** A feature that doesn't fit an existing area (e.g. `--dry-run`) gets a new prefix (`DRY-n`) and, if it has more than a few requirements, its own `system/` file. Add it to the layout above.
3. **Use RFC 2119 keywords**: MUST / MUST NOT (required), SHOULD (expected unless good reason), MAY (optional).
4. **Observable and testable.** "Fast" or "robust" is not a requirement; "MUST NOT call exiftool more than once per run" is.
5. **Describe behavior, not implementation.** Name functions only when they are the public contract (`system/overview.md`, Python API).
6. **Concrete examples** (input -> output) for anything involving formats, naming, or ordering.
7. **Every requirement has a test row** in the same `system/` file, either with test cases or as an explicit gap. A requirement with no test is a bug in the spec.

Rule of thumb: if a statement describes behavior a user or caller could observe, it goes in a spec. If it describes how code is organized, it does not.

## Tags

- `[BASELINE]`: current behavior, intended to be kept.
- `[DEFECT]`: current behavior that is wrong or dangerous; listed in `known-defects.md` as `KD-n` with the desired behavior. Its test is a characterization test (`@pytest.mark.known_defect("KD-n")`) that pins today's behavior and flips when fixed.
- `[OPEN]`: unclear whether intended. Needs an owner decision; do not change it silently.

## Test-table legend

**E** = covered by an existing test, **N** = new test to write, **I** = integration, **KD** = characterization of a defect.

## Index of changes

| Folder | Kind | Status |
|---|---|---|
| [2026-11-29-baseline](changes/2026-11-29-baseline/proposal.md) | baseline | done |
| [2026-12-04-kd-1-source-inside-target](changes/2026-12-04-kd-1-source-inside-target/proposal.md) | bug fix (KD-1) | done |
| [2026-12-04-kd-8-atomic-replace](changes/2026-12-04-kd-8-atomic-replace/proposal.md) | bug fix (KD-8) | done |
| [2026-12-04-kd-2-rename-on-conflict](changes/2026-12-04-kd-2-rename-on-conflict/proposal.md) | bug fix (KD-2) | done |
| [2026-12-04-kd-5-nikon-formats](changes/2026-12-04-kd-5-nikon-formats/proposal.md) | bug fix (KD-5) | done |
| [2026-12-04-kd-10-hidden-files](changes/2026-12-04-kd-10-hidden-files/proposal.md) | bug fix (KD-10) | done |
| [2026-12-04-kd-7-9-result-and-reporting](changes/2026-12-04-kd-7-9-result-and-reporting/proposal.md) | bug fix (KD-7, KD-9) | done |
| [2026-12-04-kd-3-positional-args](changes/2026-12-04-kd-3-positional-args/proposal.md) | bug fix (KD-3) | done |
| [2026-12-04-meta-5-kd-6-exiftool](changes/2026-12-04-meta-5-kd-6-exiftool/proposal.md) | bug fix (KD-6) + META-5 | done |
| [2026-12-04-kd-4-version](changes/2026-12-04-kd-4-version/proposal.md) | bug fix (KD-4) | done |
| [2026-12-04-kd-11-12-13-review-findings](changes/2026-12-04-kd-11-12-13-review-findings/proposal.md) | bug fix (KD-11 to KD-13), from review | done |
| [2026-12-05-baseline-test-suite](changes/2026-12-05-baseline-test-suite/proposal.md) | tests | done |
| [2026-12-05-summary-alignment](changes/2026-12-05-summary-alignment/proposal.md) | change (output format) | done |
| [2026-12-05-refactor-split-core](changes/2026-12-05-refactor-split-core/proposal.md) | refactor | in progress |
