# NEF File Manager

Sorts the files from a Nikon card (Z6III, Z5IIC, Z8) into a `Year/Date` folder hierarchy based on each photo's or clip's capture date.

```
<target>/2024/2024-07-15/DSC_0001.NEF
<target>/2024/2024-07-15/DSC_0001.JPG
```

## What it handles

- **Photos and videos:** `.NEF`, `.JPG`/`.JPEG`, `.HIF`/`.HEIF`/`.HEIC`, `.MOV`, `.MP4` and `.NEV` (N-RAW), in any letter case.
- **Companion files:** files in the same folder with the same name, in the same letter case, go along with the photo or clip, for example `DSC_0001.WAV` or `DSC_0001.xmp`. Only the last extension counts, so `DSC_0001.NEF.xmp` is not a companion.
- **Dates:** the capture date comes from EXIF. N-RAW `.NEV` clips have none that exiftool can read, so they are dated by the file's modified time.
- **Left in place, and listed in the run's output:** files of other types, and photos or clips without a readable date.
- **Ignored:** hidden files such as macOS `._*` files and `.DS_Store`, and any folder named `_Rejected`.
- **Name conflicts:** a file is never overwritten by a different file with the same name. The incoming group is renamed instead (`DSC_0001_1.NEF`, `DSC_0001_1.JPG`, ...). Files already in the library byte for byte aren't duplicated, so re-importing a card never overwrites anything. One exception creates a copy: if a companion in the library was edited since (say an `.xmp` changed by Lightroom), that group is imported again as `_1`.

## Requirements

- macOS. `--eject` uses `diskutil`, and `--copy` uses `rsync`; both ship with macOS.
- [`exiftool`](https://exiftool.org): `brew install exiftool`. Without it, only `.NEV` clips can be dated; any other photo or clip is left in place and the run ends incomplete.
- [`uv`](https://docs.astral.sh/uv/), to run with the pinned dependencies.

## Usage

```bash
./run.sh "/Volumes/NIKON Z6III/DCIM" ~/Pictures/RAW
```

`run.sh` runs `uv run --frozen python -m nef_file_manager` with the same arguments.

By default files are **moved**. Use `--copy` to leave the card untouched, which is recommended for CFexpress and SD cards:

```bash
./run.sh --copy --eject "/Volumes/NIKON Z6III/DCIM" ~/Pictures/RAW
```

### Options

- `source`, `target`: the source and target folders, as positional arguments.
- `-s`, `--source` / `-t`, `--target`: the same folders as flags. Flags and positionals can be mixed (`-s /Volumes/NIKON ~/RAW`).
- `-c`, `--copy`: copy instead of move.
- `-e`, `--eject`: eject the source's volume (only volumes under `/Volumes`) once every photo and clip has been imported. Otherwise it says why and doesn't eject. Unsupported files left on the card don't block the eject.

### Default folders

A folder that isn't given defaults to:
- Source: `~/Pictures/Nikon Transfer 2`
- Target: `~/Pictures/RAW`

### Exit status

- `0`: every photo and clip was imported or was already in the library, including a run with nothing to import. A failed eject doesn't change it.
- `1`: the run was incomplete (see the summary), the source doesn't exist, or the source is inside the target.
- `2`: invalid arguments, such as more than one source or target.

## Development

```bash
uv run --frozen pytest --cov                  # full suite; fails below 95% coverage
uv run --frozen pytest -m "not integration"   # skip tests that need real exiftool/rsync
```

Behavior is specified in [`docs/specs/`](docs/specs/README.md): one file per area under `system/`, with each requirement next to the tests that prove it. A change starts with a spec change and tests that fail first; see the workflow in `docs/specs/README.md`. Pull requests are squash-merged, and the PR title and description become the commit on `main`.
