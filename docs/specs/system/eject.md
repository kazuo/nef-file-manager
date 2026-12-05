# Eject

Baseline at commit `1f8a6df`. Conventions: `../README.md`.

## Requirements

- EJ-1 `get_mount_point` MUST return the nearest ancestor (of the resolved path, inclusive) for which `os.path.ismount` is true, or `None`. [BASELINE]
- EJ-2 If no mount point: print `Could not find mount point for <path>` and do nothing else. [BASELINE]
- EJ-3 If the mount point does not start with `/Volumes/`: print `Path <path> is not on an external volume (Mount point: <mp>)` and do nothing else. [BASELINE]
- EJ-4 Otherwise print `Ejecting volume: <mp>` and run `diskutil eject <mp>`. Exit code 0 -> `Volume ejected successfully.`; otherwise `Failed to eject volume: <stderr>`. Never raises on diskutil failure. [BASELINE]

## Tests

| Req | Test case | Status |
|---|---|---|
| EJ-1 | nearest mount wins; path itself a mount; resolves to `/` | E (`tests/test_baseline_eject.py` + existing) |
| EJ-2 | no mount point -> message, `subprocess.run` not called | E (`tests/test_baseline_eject.py`) |
| EJ-3 | mount `/` or `/System/Volumes/Data` -> not-external message, no `diskutil` | E (`tests/test_baseline_eject.py`) |
| EJ-4 | `/Volumes/X` mount: argv `['diskutil','eject','/Volumes/X']`; rc 0 -> success message | E (`test_eject_volume_success`; add message assertion) |
| EJ-4 | rc != 0 -> `Failed to eject volume: <stderr>`, no raise | E (`tests/test_baseline_eject.py`) |
