# META-5 + KD-6: one unreadable file fails the whole batch; argv length limit

- **Kind**: bug fix (KD-6) + resolution of open item META-5
- **Status**: done (2026-12-04)
- **Affects**: `system/metadata.md`, `known-defects.md`

## Why

- **META-5**: exiftool exits 1 whenever any single file can't be read (a corrupt NEF, a file removed mid-run), but it still prints valid JSON for every other file. With `check=True`, the tool discarded all of it, so every group became "no metadata". One bad file meant nothing was imported.
- **KD-6**: every path went on one command line. macOS limits a command line to about 1 MB, which a large card with long paths could exceed, failing the whole run the same way.

## What changes

- Paths are written to exiftool's stdin (`-@ -`), one per line, so there is no length limit. Still one exiftool process per run (NFR-1).
- A non-zero exit with parseable JSON keeps all returned entries. exiftool's `Error`/`Warning` lines are printed as `exiftool: <line>`. Files that failed come back without dates (-> "No capture date", XFER-2) or not at all (-> "Could not get metadata", XFER-1), so they are reported and make the run incomplete (OUT-4).
- Total failure (`{}` + `Error during batch metadata extraction`) only when exiftool is missing or returns no parseable JSON.
- A path containing a newline can't be sent on stdin; it is skipped with a message and ends up as "no metadata".

Verified against exiftool 13.65 with a corrupt file, a missing file, a non-ASCII path, and 6,000 paths (~1.3 MB).

## Decisions

- Tolerate per-file errors (proposed in the defect list; accepted when the owner asked to fix all defects, 2026-12-04).
- Read stdin as UTF-8 explicitly instead of depending on the locale.
