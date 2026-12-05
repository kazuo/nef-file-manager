# KD-3: `-s SRC TGT` silently uses the default target

- **Kind**: bug fix (KD-3)
- **Status**: done (2026-12-04)
- **Affects**: `system/cli.md`, `known-defects.md`

## Why

With `-s SRC TGT`, the positional `TGT` filled the *source* slot (which the flag then overrode), so the target fell back to `~/Pictures/RAW` without any warning. Files went somewhere you didn't ask for.

## What changes

`-s`/`-t` fill their own roles. Positional folders then fill the remaining roles, in order: source first, then target. Folders left over are an error (exit 2), never ignored.

| Command | Source | Target |
|---|---|---|
| `A B` | A | B |
| `-s A B` | A | B (was: default) |
| `-t B A` | A | B |
| `-s A` | A | default |
| `-s A -t B C` | error: too many folders | |

## Decisions

- Fill the gaps instead of rejecting any mix of flags and positionals: `-s /Volumes/NIKON ~/RAW` reads naturally and now does what it says.
- Exit 2 (argparse's usage-error code), with the message on stderr.
