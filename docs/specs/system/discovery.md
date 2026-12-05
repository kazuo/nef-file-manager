# Discovery and grouping

Baseline at commit `1f8a6df`. Conventions: `../README.md`.

First phases of `organize_raw_files`. It prints `Indexing files in <from> (Copy only: <bool>)`, then:

## Discovery

- DISC-1 MUST walk `from_folder` recursively and collect **every** file (any extension, including hidden files). [BASELINE]
- DISC-2 MUST skip any directory whose path contains a component exactly equal to `_Rejected` (case-sensitive), including all its descendants. [BASELINE]
- DISC-3 If no files are found, MUST print `No files found to organize.` and return without a summary. [BASELINE]

## Grouping

- GRP-1 Files MUST be grouped by key `(parent directory, stem)`, where stem is the filename without its last suffix. Grouping is case-sensitive: `E.NEF` and `e.jpg` are different groups. Groups never span directories. [BASELINE]
- GRP-2 Each group's **primary file** (the one whose EXIF is read) is chosen by exact-case suffix, in priority order: `.NEF`, `.nef`, `.JPG`, `.jpg`, `.HIF`, `.hif`, `.MOV`, `.mov`. First match wins. [BASELINE]
- GRP-3 A group with no primary file (e.g. `D.txt`, `G.jpeg`, `C.Nef`, `.DS_Store`, or a lone `B.xmp`) MUST be left untouched and not reported individually. [BASELINE]
- GRP-4 If no group has a primary file, MUST print `No RAW/Image files found in groups.` and return without a summary. [BASELINE]
- GRP-5 Non-image members of a group with a primary (e.g. `B.xmp` next to `B.NEF`) MUST travel with the group. Note `B.NEF.xmp` has stem `B.NEF` and therefore forms its own group (GRP-3). [BASELINE]

## Tests

| Req | Test case | Status |
|---|---|---|
| DISC-1 | nested dirs, mixed extensions and a dotfile are all indexed (observed via which are left vs moved) | N |
| DISC-2 | `_Rejected/` at top level and nested (`a/_Rejected/b/X.NEF`) untouched; `_rejected` (wrong case) and `my_Rejected` ARE processed | N (existing commit `d08b1b4` has no test) |
| DISC-3 | empty source -> prints `No files found to organize.`, no summary, no exception | N |
| GRP-1 | `A.NEF`+`A.JPG` same group (one metadata lookup, both move); same stem in two directories = two groups; `E.NEF` and `e.jpg` = two groups | N |
| GRP-2 | priority: for each pair (NEF over JPG, JPG over HIF, HIF over MOV, NEF over MOV) assert `get_batch_exif` receives the higher-priority file (spy on the fake); `.nef` lowercase works | N |
| GRP-3 | `D.txt`, `G.jpeg`, `C.Nef`, `.DS_Store`, lone `B.xmp` left in place, no output about them | N |
| GRP-4 | only non-primary files -> prints `No RAW/Image files found in groups.`, no summary, `get_batch_exif` not called | N |
| KD-10 | AppleDouble `._*` files: characterization in `../known-defects.md` | KD |
| GRP-5 | `B.xmp` with `B.NEF` travels; `B.NEF.xmp` does not | N |
