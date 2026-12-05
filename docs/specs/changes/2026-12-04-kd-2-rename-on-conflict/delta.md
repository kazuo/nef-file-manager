# Delta: KD-2 name collisions silently overwrite different files

## Added

- `XFER-12` (in `system/transfer.md`) For each group, the destination stem MUST be the first of `<stem>`, `<stem>_1`, `<stem>_2`, ... for which every member's destination `<stem'><suffix>` is absent, is the source itself, or is byte-identical to the member. All members use that stem. Different files MUST never overwrite each other. [BASELINE]
- `XFER-13` (in `system/transfer.md`) If the chosen stem differs from the original and at least one member is not yet at its destination, MUST print `Name conflict in <dir>: <stem> -> <stem'>` and count the group in `Groups renamed`. Per-file messages end with ` as <newname>` when renamed. [BASELINE]
- `XFER-14` (in `system/transfer.md`) Copy mode: if the destination is byte-identical to the source, MUST print `Already imported: <name>` (plus ` as <newname>` when renamed), transfer nothing, and not count it. Move mode transfers as usual (replacing the identical copy). [BASELINE]

## Changed after review (2026-12-04)

- `XFER-12`: a candidate stem that already holds another photo/video under a suffix the group lacks is accepted only if that file is the same shot (same capture time to the second); otherwise the group gets `_n`. Without this, a RAW-only shot and a different JPG-only shot with the same name were stored as one RAW+JPG pair. A first version rejected any such file, which split dual-slot RAW+JPEG imports; comparing capture time was the owner's decision (2026-12-04).
- Considered and kept as designed: a group with an edited sidecar on the card is re-imported as `_1` (see proposal, Decisions). Nikon cameras don't write `.xmp`, so this needs a sidecar edited on the card itself.

## Modified

- `XFER-6`: replacement now only happens for byte-identical files in move mode; differing files go through XFER-12. `[OPEN: overwrite intended?]` resolved.
- `OUT-1`: summary includes `Groups renamed:` after `Folders created:`.
- Python API: `transfer_single_file(..., dest_name: str | None = None)`; new public helper `free_group_stem(paths, stem, folder) -> str`.
- `SAFE-4`: satisfied (KD-1, KD-2, KD-8 fixed). Tag `[DEFECT]` -> `[BASELINE]`.

## Tests (`tests/test_kd2_name_conflicts.py`)

| Req | Test case | Status |
|---|---|---|
| XFER-12/13 | `100/DSC_0001.{NEF,JPG}` + `101/DSC_0001.{NEF,JPG,xmp}` same day (move and copy) -> second group stored as `DSC_0001_1.*`, pairs stay together, message and summary count | N |
| XFER-12 | library already has `A.NEF` and `A_1.NEF` (different) -> new `A.NEF` stored as `A_2.NEF`; existing untouched | N |
| XFER-14 | copy mode, identical dest -> `Already imported`, no conflict | N |
| XFER-14 | move mode, identical dest -> card copy moved in, card emptied | N |
| XFER-12/13 | re-run same card (copy) -> same tree, no conflict message, 0 copied | N |
