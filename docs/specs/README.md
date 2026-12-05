# Specs

How behavior is specified in this project, and where to find it.

## Layout

```
docs/specs/
  README.md            this guide (rules + workflow)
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
  changes/             work in progress: one folder per open feature or bug fix
    _template/         copy this to start a change
    YYYY-MM-DD-<slug>/ deleted when the change merges
      proposal.md      why, scope, decisions, status
      delta.md         requirement changes (added/modified/removed) + test cases
```

Two layers, on purpose:

- **`system/` is the source of truth for how the tool behaves today.** Read it to understand the system. Each file is small and self-contained: its requirements and the tests that prove them sit together.
- **`changes/` holds work in progress.** Each feature or bug fix gets its own folder describing only what it changes. When the change merges, its delta is folded into `system/` and the folder is deleted.
- **Git is the changelog.** PRs are squash-merged; the PR title and description become the commit on `main`, so `git log` is the history. There is no changelog file or index of changes.

## Change workflow

1. **Start**: copy `changes/_template/` to `changes/YYYY-MM-DD-<slug>/` (date the work starts; slug is short kebab-case, e.g. `2026-12-05-dry-run`, or `2026-12-05-kd-15-<what>` for a defect). For a defect fix, put the `KD-n` in the slug and link the folder from `known-defects.md`.
2. **Specify**: fill `proposal.md` (status `draft`) and `delta.md`. Resolve open decisions with the owner; status becomes `accepted`.
3. **Test first**: write the tests listed in `delta.md`. For defect fixes, the desired-behavior test fails (or is `xfail(strict=True)`) before the fix.
4. **Implement**: status `in-progress`. Code until the delta's tests pass.
5. **Merge the delta** (same PR): apply every added/modified/removed requirement and test row to the matching `system/` file. A decision a future reader needs (especially an owner decision) becomes a one-line `Why:` under its requirement. For a defect: retag `[DEFECT]` -> `[BASELINE]`, and mark the KD row fixed with the date and the PR number.
6. **Delete the change folder** in the same PR, and write the PR description as the changelog entry: what changed for the user, requirement IDs and `KD-n` touched, decisions, how it was verified.

A PR that changes behavior without an updated `system/` file is incomplete. Delete the folder in the PR's last commit, so reviewers can still read it in the earlier commits; after the squash merge it lives on in the PR.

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
