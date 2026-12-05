# Discovery and grouping

Baseline at commit `1f8a6df`. Conventions: `../README.md`.

First phases of `organize_raw_files`. It prints `Indexing files in <from> (Copy only: <bool>)`, then:

## Discovery

- DISC-1 MUST walk `from_folder` recursively and collect every **non-hidden** file (any extension; see DISC-6). [BASELINE]
- DISC-2 MUST skip any directory whose path contains a component exactly equal to `_Rejected` (case-sensitive), including all its descendants. [BASELINE]
- DISC-4 If `from_folder` equals `to_folder` or is inside it (after `Path.resolve()`, comparing folder identity by device and inode so case-insensitive spellings match), `organize_raw_files` MUST print `Error: Source folder '<src>' is inside target folder '<tgt>'.` and return without indexing, transferring, or printing a summary. [BASELINE] (fixed KD-1)
  - Why: running on part of your own library is almost certainly a mistake, so refusing is clearer than a run that does nothing.
- DISC-5 If `to_folder` is inside `from_folder`, discovery MUST skip the `to_folder` subtree, matched by folder identity (device + inode), not spelling. Example: source `~/Pictures`, target `~/Pictures/RAW` -> `~/Pictures/RAW/**` is never indexed. [BASELINE] (fixed KD-1)
  - Why: a target inside the source (`~/Pictures` → `~/Pictures/RAW`) is a reasonable layout, and skipping its subtree is safe.
- DISC-6 MUST skip every file and folder below the source whose name starts with `.`: AppleDouble `._*`, `.DS_Store`, `.Trashes`, `.Spotlight-V100`, leftover `.<name>.partial` (XFER-11). They are not transferred, not sent to exiftool, and not reported. [BASELINE] (fixed KD-10)
  - Why: every name starting with `.` is ignored, not only `._*`, so macOS metadata and this tool's own leftover temp files never get imported. In move mode they stay on the card; formatting it in camera removes them.
- DISC-3 If no files are found, MUST print `No files found to organize.` and return without a summary. [BASELINE]

## Grouping

- GRP-1 Files MUST be grouped by key `(parent directory, stem)`, where stem is the filename without its last suffix. Grouping is case-sensitive: `E.NEF` and `e.jpg` are different groups. Groups never span directories. [BASELINE]
- GRP-2 Each group's **primary file** (the one whose date is read) is chosen by **case-insensitive** suffix, in priority order: `.nef`, `.jpg`, `.jpeg`, `.hif`, `.heif`, `.heic`, `.mov`, `.mp4`, `.nev`. First match wins. This is every media type the Nikon Z6III, Z5IIC and Z8 write. [BASELINE] (fixed KD-5)
  - Why: the supported set is every media file the Nikon Z6III, Z5IIC and Z8 write (owner decision, 2026-12-04); other brands' raw formats (`.ARW`, `.CR3`, `.dng`) stay out. `.mov`/`.mp4` outrank `.nev` so an EXIF date is used whenever one exists.
- GRP-3 A group with no primary file (e.g. `D.txt`, `B.ARW`, or a lone `B.xmp`) MUST be left untouched. Each file in it MUST be reported as `Left in place (unsupported type): <path>`, and the group counted in `Unsupported groups` (OUT-1). [BASELINE] (fixed KD-5)
- GRP-4 If no group has a primary file, MUST print `No RAW/Image files found in groups.` and return without a summary. [BASELINE]
- GRP-5 Non-image members of a group with a primary (e.g. `B.xmp` next to `B.NEF`) MUST travel with the group. Note `B.NEF.xmp` has stem `B.NEF` and therefore forms its own group (GRP-3). [BASELINE]

## Tests

| Req | Test case | Status |
|---|---|---|
| DISC-1 | nested dirs and mixed extensions are all indexed (observed via which are left vs moved) | E (`tests/test_baseline_discovery.py`) |
| DISC-6 | AppleDouble, `.DS_Store`, `.partial`, `.Trashes`, `.Spotlight-V100`, nested `._*` (move and copy): untouched, not sent to exiftool, not reported; only-hidden card -> nothing to do | E (`tests/test_kd10_hidden_files.py`) |
| DISC-2 | `_Rejected/` at top level and nested (`a/_Rejected/b/X.NEF`) untouched; `_rejected` (wrong case) and `my_Rejected` ARE processed | E (`tests/test_baseline_discovery.py`) |
| DISC-3 | empty source -> prints `No files found to organize.`, no summary, no exception | E (`tests/test_baseline_discovery.py`) |
| DISC-4 | source inside target (move and copy) and source == target: files untouched, error printed, no summary, `get_batch_exif` not called | E (`tests/test_kd1_source_target_overlap.py`) |
| DISC-4/5 | same folder or nested target spelled with different case on case-insensitive APFS -> refused / not re-indexed | E (`tests/test_kd1_source_target_overlap.py`) |
| DISC-5 | source contains target with an organized file: it is not re-indexed or touched; new files organized | E (`tests/test_kd1_source_target_overlap.py`) |
| GRP-1 | `A.NEF`+`A.JPG` same group (one metadata lookup, both move); same stem in two directories = two groups; `E.NEF` and `e.jpg` = two groups | E (`tests/test_baseline_discovery.py`) |
| GRP-2 | every supported extension in mixed case is transferred; priority nef > mp4, jpeg > heic, mov > mp4, mp4 > nev | E (`tests/test_kd5_nikon_formats.py`) |
| GRP-2 | remaining pairs (NEF over JPG, JPG over HIF, HIF over MOV) | E (`tests/test_baseline_discovery.py`) |
| GRP-3 | `notes.txt`, `B.ARW` left in place, reported and counted; `.DS_Store` not reported | E (`tests/test_kd5_nikon_formats.py`) |
| GRP-4 | only non-primary files -> prints `No RAW/Image files found in groups.`, no summary, `get_batch_exif` not called | E (`tests/test_baseline_discovery.py`) |
| GRP-5 | `B.xmp` with `B.NEF` travels; `B.NEF.xmp` does not | E (`tests/test_baseline_discovery.py`) |
