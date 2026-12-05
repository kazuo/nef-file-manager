# KD-2: name collisions silently overwrite different files

- **Kind**: bug fix (KD-2)
- **Status**: done (2026-12-04)
- **Affects**: `system/overview.md`, `system/transfer.md`, `system/safety.md`, `known-defects.md`

## Why

Cameras restart numbering per folder (`100NCD90/DSC_0001.NEF`, `101NCD90/DSC_0001.NEF`). When two different shots with the same name land on the same day, the second overwrote the first; in move mode the first was then gone for good.

## What changes

Before a group is transferred, the tool picks the name it is stored under in the date folder: the original stem, or `<stem>_1`, `<stem>_2`, ... The first candidate wins where **every** member's destination is either free or already holds a byte-identical file. The whole group gets the same suffix, so sidecars stay paired.

```
card/100NCD90/DSC_0001.NEF, .JPG          -> 2023-07-15/DSC_0001.NEF, .JPG
card/101NCD90/DSC_0001.NEF, .JPG, .xmp    -> 2023-07-15/DSC_0001_1.NEF, .JPG, .xmp
  Name conflict in .../2023-07-15: DSC_0001 -> DSC_0001_1
```

- Identical file already at the destination: copy mode skips it (`Already imported: <name>`, not counted); move mode moves it in as before, replacing the identical copy, so the card is emptied.
- Re-running the same card is idempotent: each group maps back onto the names it got the first time, nothing is duplicated, and no conflict is reported.
- The summary gains a `Groups renamed:` line.

## Decisions

- **Rename the group** (owner decision, 2026-12-04). Rejected: skip-and-report (leaves files on the card) and stop-the-run (one conflict blocks the whole import).
- "Same file" means byte-identical (`filecmp.cmp(shallow=False)`), not same size/date.
- A group with *any* differing member is renamed as a whole. Consequence: if a sidecar at the destination was edited (e.g. an `.xmp` changed by Lightroom), re-importing that card creates a `_1` copy of the group instead of overwriting the edit.

- Same name, different file type already in the library (owner, 2026-12-04): pair only when the capture times match to the second, so dual-slot RAW/JPEG imported card by card stays paired and different shots stay apart.

## Out of scope

- Renaming according to a user-chosen pattern.
- Detecting duplicates under different names.
