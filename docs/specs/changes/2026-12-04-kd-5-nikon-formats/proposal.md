# KD-5: Nikon file types left on the card

- **Kind**: bug fix (KD-5)
- **Status**: done (2026-12-04)
- **Affects**: `system/discovery.md`, `system/metadata.md`, `system/transfer.md`, `system/overview.md`, `known-defects.md`

## Why

Only exact-case `.NEF/.nef/.JPG/.jpg/.HIF/.hif/.MOV/.mov` were recognized. A Z6III, Z5IIC or Z8 also writes `.MP4` (H.264 video) and `.NEV` (N-RAW video), and those were silently left on the card, as was anything with an unexpected case (`.Nef`, `.jpeg`).

## What changes

- Supported primary types, case-insensitive, in priority order: `.nef`, `.jpg`, `.jpeg`, `.hif`, `.heif`, `.heic`, `.mov`, `.mp4`, `.nev`. Companions with the same stem (`.WAV` voice memos, `.xmp`) still travel with the group.
- `.NEV` files are dated from their file modified time, because exiftool (13.65) cannot read them. They are never passed to exiftool, so one clip cannot fail the whole metadata batch (META-4/META-5). The run prints `Using file modified time for <name>`.
- Groups with no supported file are listed (`Left in place (unsupported type): <path>`, hidden files excepted) and counted in the summary (`Unsupported groups:`).

## Decisions

- Supported set = every media file the Nikon Z6III, Z5IIC and Z8 write (owner, 2026-12-04). Other brands' raw formats (`.ARW`, `.CR3`, `.dng`) stay out.
- NEV date from file modified time (owner, 2026-12-04). The camera writes it in its local time, which matches how photos are filed. Caveat: if a file was copied by a tool that did not preserve timestamps before reaching this tool, the date is the copy time.
- In a group, `.MP4`/`.MOV` outrank `.NEV`, so an EXIF date is preferred whenever one is available.

## Review (2026-12-04)

The claim that mtime "matches how photos are filed" is wrong across daylight saving on FAT/exFAT cards: see KD-14 (open). A NEV whose mtime can't be read no longer crashes the run (OUT-5).

## Out of scope

- Whether MOV/MP4 `CreateDate` is UTC rather than local (see open questions in `known-defects.md`); needs a real clip to check.
- AppleDouble `._*` files (KD-10).
