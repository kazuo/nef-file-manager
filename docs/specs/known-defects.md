# Known defects and open questions

Verified against the baseline code (commit `1f8a6df`). Each defect gets its own folder under `changes/` when work starts; link it in the **Change** column. When fixed, set **Status** to `fixed YYYY-MM-DD`. Rows are never deleted.

All baseline defects KD-1 to KD-13 and META-5 are fixed as of 2026-12-04. Open: KD-14 (NEV daylight-saving offset) and question 5 (MOV/MP4 time zone); both need a real card/clip.

## Defects

| ID | Defect | Today | Desired (proposal) | Change | Status |
|---|---|---|---|---|---|
| KD-1 | **Data loss when source lies inside the target tree** (e.g. re-running on `out/2023/2023-07-15`). Dest == source, so XFER-6 deletes the file, then the move fails. Verified: file gone after the run. | Source file destroyed (move mode). Copy mode likewise unlinks dest==source before rsync. | Skip when `src.resolve() == dest.resolve()`; refuse when source is inside target. | [changes/2026-12-04-kd-1-source-inside-target](changes/2026-12-04-kd-1-source-inside-target/proposal.md) | fixed 2026-12-04 |
| KD-2 | **Silent overwrite on name collision** between different source dirs (`100/A.NEF`, `101/A.NEF` same day). Verified: only the last survives. | Later file replaces earlier; in move mode the earlier source is gone. | Rename the whole group with `_n` (owner decision). | [changes/2026-12-04-kd-2-rename-on-conflict](changes/2026-12-04-kd-2-rename-on-conflict/proposal.md) | fixed 2026-12-04 |
| KD-3 | `-s SRC TGT`: positional `TGT` lands in `source` slot, target silently falls back to default `~/Pictures/RAW`. Verified. | Files may go to an unintended folder. | Treat positionals as fill-the-gaps, or error on ambiguity. | [changes/2026-12-04-kd-3-positional-args](changes/2026-12-04-kd-3-positional-args/proposal.md) | fixed 2026-12-04 |
| KD-4 | Version mismatch: `__version__ = "1.0.0"` vs `pyproject` `0.1.0`. | Inconsistent. | Single source of truth. | [changes/2026-12-04-kd-4-version](changes/2026-12-04-kd-4-version/proposal.md) | fixed 2026-12-04 |
| KD-5 | `RE_IMAGE_EXT` is defined but unused; extension handling is exact-case and a fixed list. `.Nef`, `.jpeg`, `.heic`, `.ARW`, `.dng` are never primary; their groups stay behind silently. | Silent skips (GRP-3). | Owner decision 2026-12-04: transfer every media file the Nikon Z6III, Z5IIC and Z8 write: `.NEF`, `.JPG`, `.HIF`, `.NEV` (N-RAW video), `.MOV`, `.MP4`, matched case-insensitively. Report groups left behind. NEV dated by file modified time (owner decision). | [changes/2026-12-04-kd-5-nikon-formats](changes/2026-12-04-kd-5-nikon-formats/proposal.md) | fixed 2026-12-04 |
| KD-6 | All primary paths go on one `exiftool` command line. A very large card may exceed the OS argument limit (not reproduced). | Would surface as META-4 total failure. | Use `-@ argfile` or chunk. | [changes/2026-12-04-meta-5-kd-6-exiftool](changes/2026-12-04-meta-5-kd-6-exiftool/proposal.md) | fixed 2026-12-04 |
| KD-7 | No success signal: `organize_raw_files` returns `None`, exit code is 0 even when transfers failed, and `--eject` proceeds regardless. In move mode with failures the card could be ejected with files unprocessed. | Eject after partial failure. | Return a result object; eject only if all succeeded. | [changes/2026-12-04-kd-7-9-result-and-reporting](changes/2026-12-04-kd-7-9-result-and-reporting/proposal.md) | fixed 2026-12-04 |
| KD-8 | Dest is deleted **before** the copy/move starts. A failing rsync (disk full, I/O error) loses the pre-existing dest file as well. | Pre-existing file lost on failure. | Transfer to temp name, then atomic replace. | [changes/2026-12-04-kd-8-atomic-replace](changes/2026-12-04-kd-8-atomic-replace/proposal.md) | fixed 2026-12-04 |
| KD-9 | Skipped groups for missing date (XFER-2) are not reported; user cannot tell why files remain. | Silent. | Print a warning per skipped group. | [changes/2026-12-04-kd-7-9-result-and-reporting](changes/2026-12-04-kd-7-9-result-and-reporting/proposal.md) | fixed 2026-12-04 |
| KD-10 | Hidden AppleDouble files (`._DSC_0001.NEF`, created on non-APFS cards) match GRP-2 and are treated as primaries; behavior untested. | Unknown. | Ignore dotfiles explicitly. | [changes/2026-12-04-kd-10-hidden-files](changes/2026-12-04-kd-10-hidden-files/proposal.md) | fixed 2026-12-04 |
| KD-11 | Unexpected errors while placing a group (unwritable target, file vanishing) escaped `organize_raw_files` as a traceback: no summary, no result. Found in review. | Crash mid-run. | Catch per group, count as not imported. | [changes/2026-12-04-kd-11-12-13-review-findings](changes/2026-12-04-kd-11-12-13-review-findings/proposal.md) | fixed 2026-12-04 |
| KD-12 | Default source missing: the trailing-space fallback tried a folder named `" "` in the current directory. Found in review. | Could organize the wrong folder. | Fallback only for a supplied source. | [changes/2026-12-04-kd-11-12-13-review-findings](changes/2026-12-04-kd-11-12-13-review-findings/proposal.md) | fixed 2026-12-04 |
| KD-13 | `get_image_datetime` raised `IndexError` on an empty list value. Found in review. | Crash. | Fall through like other bad values. | [changes/2026-12-04-kd-11-12-13-review-findings](changes/2026-12-04-kd-11-12-13-review-findings/proposal.md) | fixed 2026-12-04 |
| KD-14 | NEV dates come from file mtime. On FAT32/exFAT cards (no UTC offset stored) macOS converts the camera's wall-clock time with the Mac's *current* UTC offset, and `datetime.fromtimestamp` applies the offset of the *recording* date. Across daylight saving the date is one hour off: a clip filmed 23:30 in July, imported in December (PST), files under the next day. Found in review (verified with FAT32 and exFAT disk images). | NEV clips near midnight can land a day off from that evening's photos. | Read card mtimes with the current offset when the source is a FAT/exFAT volume; needs checking against a real Z6III/Z8 card first (does the camera store an exFAT UTC offset?). | | open |

## Characterization tests

Marked `@pytest.mark.known_defect("KD-n")`. They pin today's behavior and are rewritten to assert the desired behavior when the fix lands. 

| ID | Test case | Status |
|---|---|---|
| KD-1 | fixed; replaced by desired-behavior tests in `tests/test_kd1_source_target_overlap.py` | done |
| KD-2 | fixed; replaced by desired-behavior tests in `tests/test_kd2_name_conflicts.py` | done |
| KD-4 | fixed; tests in `tests/test_kd4_version.py` | done |
| KD-5 | fixed; replaced by desired-behavior tests in `tests/test_kd5_nikon_formats.py` | done |
| KD-6 | fixed; 6,000-path real-exiftool test in `tests/test_meta5_kd6_exiftool.py` | done |
| KD-7, KD-9 | fixed; replaced by desired-behavior tests in `tests/test_kd7_kd9_result.py` | done |
| KD-8 | fixed; replaced by desired-behavior tests in `tests/test_kd8_atomic_replace.py` | done |
| KD-10 | fixed; replaced by desired-behavior tests in `tests/test_kd10_hidden_files.py` | done |
| KD-14 | not reproducible without a FAT/exFAT volume holding a timestamp from the other side of a DST change (a review reproduced it with `hdiutil` disk images); test to come with the fix | gap |

## Open questions for the owner

1. ~~Is overwrite-on-collision (XFER-6) intentional?~~ Resolved 2026-12-04: identical files count as already imported; different files are renamed (KD-2).
2. ~~Should unsupported groups be reported?~~ Resolved 2026-12-04: yes (KD-5). Missing-date groups are reported too (KD-9).
3. ~~Should `exiftool` warnings be tolerated per file (META-5)?~~ Resolved 2026-12-04: yes.
4. Is Linux support ever wanted (ENV-4, `diskutil`)?
5. MOV/MP4 `CreateDate` is UTC per the QuickTime spec; photos use camera local time. If Nikon follows the spec, evening clips land in the next day's folder. Check against a real Z6III/Z8 clip (`exiftool -a -G1 -time:all clip.MOV`).
