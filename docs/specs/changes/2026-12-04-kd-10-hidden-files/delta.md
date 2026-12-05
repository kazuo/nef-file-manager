# Delta: KD-10 hidden files treated as photos

## Modified

- `DISC-1` (in `system/discovery.md`): collects every **non-hidden** file (any extension).
- `GRP-3`: the hidden-files exception is removed; hidden files never reach grouping (DISC-6).

## Added

- `DISC-6` (in `system/discovery.md`): discovery MUST skip every file and folder below the source whose name starts with `.` (AppleDouble `._*`, `.DS_Store`, `.Trashes`, `.Spotlight-V100`, `.<name>.partial`). They are not transferred, not sent to exiftool, and not reported. [BASELINE]

## Tests (`tests/test_kd10_hidden_files.py`)

| Req | Test case | Status |
|---|---|---|
| DISC-6 | `._*.NEF`, `._*.NEV`, `.DS_Store`, `.partial`, `.Trashes/…/X.NEF`, `.Spotlight-V100/…`, nested `._*.JPG` next to real files (move and copy): only real files transferred and sent to exiftool; hidden untouched; nothing reported | N |
| DISC-6 | card with only hidden items -> `No files found to organize.`, exiftool not called | N |
