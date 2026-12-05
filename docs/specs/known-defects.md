# Known defects and open questions

Verified against the baseline code (commit `1f8a6df`). Each defect gets its own folder under `changes/` when work starts; link it in the **Change** column. When fixed, set **Status** to `fixed YYYY-MM-DD`. Rows are never deleted.

Suggested priority: data loss first (KD-1, KD-8, KD-2), then KD-7, KD-3, then the rest.

## Defects

| ID | Defect | Today | Desired (proposal) | Change | Status |
|---|---|---|---|---|---|
| KD-1 | **Data loss when source lies inside the target tree** (e.g. re-running on `out/2023/2023-07-15`). Dest == source, so XFER-6 deletes the file, then the move fails. Verified: file gone after the run. | Source file destroyed (move mode). Copy mode likewise unlinks dest==source before rsync. | Skip when `src.resolve() == dest.resolve()`; refuse when source is inside target. | | open |
| KD-2 | **Silent overwrite on name collision** between different source dirs (`100/A.NEF`, `101/A.NEF` same day). Verified: only the last survives. | Later file replaces earlier; in move mode the earlier source is gone. | Detect and skip/rename/report. **Needs owner decision.** | | open |
| KD-3 | `-s SRC TGT`: positional `TGT` lands in `source` slot, target silently falls back to default `~/Pictures/RAW`. Verified. | Files may go to an unintended folder. | Treat positionals as fill-the-gaps, or error on ambiguity. | | open |
| KD-4 | Version mismatch: `__version__ = "1.0.0"` vs `pyproject` `0.1.0`. | Inconsistent. | Single source of truth. | | open |
| KD-5 | `RE_IMAGE_EXT` is defined but unused; extension handling is exact-case and a fixed list. `.Nef`, `.jpeg`, `.heic`, `.ARW`, `.dng` are never primary; their groups stay behind silently. | Silent skips (GRP-3). | Decide the supported set; report skipped groups. **Needs owner decision.** | | open |
| KD-6 | All primary paths go on one `exiftool` command line. A very large card may exceed the OS argument limit (not reproduced). | Would surface as META-4 total failure. | Use `-@ argfile` or chunk. | | open |
| KD-7 | No success signal: `organize_raw_files` returns `None`, exit code is 0 even when transfers failed, and `--eject` proceeds regardless. In move mode with failures the card could be ejected with files unprocessed. | Eject after partial failure. | Return a result object; eject only if all succeeded. | | open |
| KD-8 | Dest is deleted **before** the copy/move starts. A failing rsync (disk full, I/O error) loses the pre-existing dest file as well. | Pre-existing file lost on failure. | Transfer to temp name, then atomic replace. | | open |
| KD-9 | Skipped groups for missing date (XFER-2) are not reported; user cannot tell why files remain. | Silent. | Print a warning per skipped group. | | open |
| KD-10 | Hidden AppleDouble files (`._DSC_0001.NEF`, created on non-APFS cards) match GRP-2 and are treated as primaries. With real exiftool, a garbage `._*.NEF` comes back with no date (rc 0), so the group is skipped silently (XFER-2); mixed into a batch with other failures it can trigger META-4/META-5. | Silent skip; noisy failures. | Ignore dotfiles explicitly. | | open |

## Characterization tests

Marked `@pytest.mark.known_defect("KD-n")`. They pin today's behavior and are rewritten to assert the desired behavior when the fix lands. Tests for KD-3, KD-7 (CLI side), and KD-9 are listed in `system/cli.md` and `system/transfer.md`.

| ID | Test case | Status |
|---|---|---|
| KD-1 | source inside `target/2023/2023-07-15`, move mode -> file destroyed (assert not exists) | N |
| KD-1 | same in copy mode | N |
| KD-2 | `100/A.NEF` and `101/A.NEF` same date -> single `A.NEF` with content of the later one processed; document order dependence | N |
| KD-4 | `__version__` vs `pyproject` version: currently differ (marked `xfail(strict=True)` asserting equality) | N |
| KD-5 | `.Nef`, `.jpeg`, `.heic`, `.dng` groups left untouched (characterization) | N |
| KD-6 | not reproducible in unit tests; integration `slow` test with ~50k generated paths MAY be added later; until then argv size is only asserted via NFR-1 | gap |
| KD-7 | `organize_raw_files` returns `None`; CLI exit 0 with failures; eject still called | N |
| KD-8 | existing dest + rsync failure -> dest deleted, source intact | N |
| KD-10 | `._A.NEF` next to `A.NEF`: with real exiftool the `._` group has no date and is left behind silently; with a fake exiftool that returns a date it is moved. Pin the real-exiftool behavior (integration) | N, I |

## Open questions for the owner

1. Is overwrite-on-collision (XFER-6) intentional (re-import of the same card)? Likely yes for same file, but not for different files (KD-2).
2. Should unsupported/unknown groups be reported (KD-5, KD-9)?
3. Should `exiftool` warnings be tolerated per file (META-5)?
4. Is Linux support ever wanted (ENV-4, `diskutil`)?
