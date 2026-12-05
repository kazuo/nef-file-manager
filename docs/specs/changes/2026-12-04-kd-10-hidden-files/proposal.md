# KD-10: hidden files treated as photos

- **Kind**: bug fix (KD-10)
- **Status**: done (2026-12-04)
- **Affects**: `system/discovery.md`, `known-defects.md`

## Why

macOS writes AppleDouble files (`._DSC_0001.NEF`) next to every file it touches on exFAT/FAT cards. Their names end in `.NEF`/`.NEV`/`.JPG`, so they were picked as primaries. A `._*.NEF` was sent to exiftool, which cannot read it, so the whole run's metadata could fail (META-4). Since KD-5, a `._*.NEV` would have been dated by mtime and copied into the library as junk. A card used with a Mac also has `.Trashes/` (photos deleted in Finder) and `.Spotlight-V100/` (index files), which would be imported or reported as unsupported.

## What changes

Discovery ignores every file and every folder whose name starts with `.`, below the source folder. Hidden items are never transferred, never sent to exiftool, and never reported. They stay where they are.

## Decisions

- Ignore all hidden names, not only `._*`: also covers `.DS_Store`, `.Trashes`, `.Spotlight-V100`, `.fseventsd`, and this tool's own leftover `.<name>.partial` files (XFER-11).
- The source folder itself may be hidden; only its contents are filtered.
- In move mode, AppleDouble files stay on the card. They are metadata macOS manages; formatting the card in camera removes them.

## Out of scope

- Deleting AppleDouble files.
