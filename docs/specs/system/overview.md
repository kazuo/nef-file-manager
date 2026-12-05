# Overview

Baseline at commit `1f8a6df`. Conventions: `../README.md`.

## Purpose and scope

A macOS command-line tool that takes a folder of camera files (everything a Nikon Z6III, Z5IIC or Z8 writes: NEF, JPG, HIF, MOV, MP4, NEV, plus same-named companions such as WAV voice memos), reads each shot's capture date from EXIF via `exiftool`, and places the files into `<target>/<YYYY>/<YYYY-MM-DD>/`. It either moves files or copies them (via `rsync`), and can optionally eject the source volume afterward.

In scope: CLI, folder scanning, grouping, date extraction, destination layout, transfer, eject, console output.
Out of scope: GUI, renaming files, deduplication, content verification (checksums), non-macOS platforms, EXIF writing.

Pipeline (`organize_raw_files`), in order: [discovery and grouping](discovery.md) -> [metadata and date](metadata.md) -> [destination, transfer, summary](transfer.md). Then optionally [eject](eject.md). Cross-cutting guarantees: [safety](safety.md).

## Environment and dependencies

- ENV-1 MUST run on Python >= 3.13 (`pyproject.toml`). [BASELINE]
- ENV-2 MUST have `exiftool` on `PATH`. No pre-flight check exists; if missing, see META-4. [BASELINE]
- ENV-3 Copy mode MUST have `rsync` on `PATH`. Eject MUST have `diskutil` (macOS). [BASELINE]
- ENV-4 Targets macOS. `os.chflags` is used when available and silently skipped when the platform lacks it. [BASELINE]
- ENV-5 Entry points: `python -m nef_file_manager ...` and `./run.sh ...` (wraps `uv run --frozen python -m nef_file_manager`). [BASELINE]

## Python API (`nef_file_manager.core`, re-exported from the package)

| Function | Contract |
|---|---|
| `organize_raw_files(from_folder: str, to_folder: str, copy_only: bool = False) -> OrganizeResult` | The full pipeline; result per OUT-4. |
| `get_batch_exif(file_paths: list[str]) -> dict[str, dict]` | One `exiftool` call; returns `{SourceFile: metadata}`; `{}` on empty input or any error. |
| `get_image_datetime(exif: dict) -> datetime \| None` | See DATE rules. |
| `create_folder(exif: dict, base_folder: str) -> tuple[str \| None, bool]` | Creates `<base>/<YYYY>/<YYYY-MM-DD>`; returns `(path, created_date_folder)` or `(None, False)` if no date. |
| `transfer_single_file(file_path: Path, to_image_folder: str, copy_only: bool = False, dest_name: str \| None = None) -> TransferOutcome` | Moves/copies one file, stored as `dest_name` (default: same name); returns `TRANSFERRED`, `SKIPPED` (already there) or `FAILED`; never raises. |
| `free_group_stem(paths: list[Path], stem: str, folder: Path, capture_exif: dict \| None = None) -> str` | Destination stem for a group per XFER-12. Importable from `core`. |
| `pick_primary(paths: list[Path]) -> Path \| None` | Primary file of a group per GRP-2 (`PRIMARY_EXTENSIONS`). Importable from `core`. |
| `file_modify_date(path: Path) -> dict` | META-6 metadata entry from the file's mtime. Importable from `core`. |
| `get_mount_point(path: str) -> str \| None` | Walks up from the resolved path to the nearest mount point. |
| `eject_volume(path: str) -> None` | Ejects the volume if it is under `/Volumes/`. |

Code layout (one module per spec area; every function above is importable from `nef_file_manager.core`, which re-exports them):

| Module | Contents |
|---|---|
| `core.py` | `organize_raw_files` and its phases (`_select_primaries`, `_place_group`); re-exports |
| `discovery.py` | `overlap_error`, `index_groups` (walk + grouping) |
| `media.py` | `PRIMARY_EXTENSIONS`, `MTIME_DATED_EXTENSIONS`, `pick_primary` |
| `metadata.py` | `get_batch_exif`, `get_image_datetime`, `file_modify_date`, `read_run_metadata` |
| `layout.py` | `create_folder`, `free_group_stem` (+ capture-time cache) |
| `transfer.py` | `TransferOutcome`, `transfer_single_file` |
| `result.py` | `OrganizeResult`, summary printing |
| `volume.py` | `get_mount_point`, `eject_volume` |
| `__main__.py` | CLI: `main()` plus argument helpers |

The names in `core` are re-exported copies: to change behavior in a test, patch the function in its home module (for example `metadata.get_batch_exif`), not `core.<name>`. The CLI is the exception: `__main__` imports `organize_raw_files`, `eject_volume` and `overlap_error` by name, and tests patch `organize_raw_files` and `eject_volume` there.

Tests that replace a function patch it in its home module (e.g. `metadata.get_batch_exif`), since cross-module calls go through the module.

`__init__.py` exports the first five only (`__all__`); `get_mount_point` and `eject_volume` are importable from `core`. Package `__version__` comes from `pyproject.toml`: the adjacent one if its project name is `nef-file-manager`, else installed metadata, else `0+unknown`; currently `0.1.0`. (fixed KD-4)

Why (version): `0.1.0` is the packaging version (`1.0.0` only ever existed in `__init__.py`); no build backend was added for this because it would change `uv.lock` and how `run.sh --frozen` behaves.

## Non-functional

- NFR-1 Metadata cost is one `exiftool` process per run, not per file (META-1). [BASELINE]
- NFR-2 Console output only; no log file, no machine-readable output, no `--dry-run`, no `--verbose/--quiet`. [BASELINE]
- NFR-3 Dependencies: standard library only (runtime). `pytest` is dev-only. [BASELINE]

## Worked example

Source:
```
card/100NCD90/DSC_0001.NEF   (CreateDate 2023:07:15 10:00:00)
card/100NCD90/DSC_0001.JPG
card/100NCD90/DSC_0001.xmp
card/100NCD90/DSC_0002.MOV   (CreateDate 2023:07:16 09:00:00)
card/_Rejected/DSC_0003.NEF
card/notes.txt
```
`python -m nef_file_manager --copy card out` produces:
```
out/2023/2023-07-15/DSC_0001.NEF  DSC_0001.JPG  DSC_0001.xmp
out/2023/2023-07-16/DSC_0002.MOV
```
Summary: 2 groups, 4 files copied, 2 folders created. `_Rejected/DSC_0003.NEF` and `notes.txt` are untouched; the source is unchanged.

## Tests

| Req | Test case | Status |
|---|---|---|
| ENV-1 | `requires-python` in `pyproject.toml` is `>=3.13` (metadata test) | E (`tests/test_baseline_safety_nfr.py`) |
| ENV-2/META-4 | exiftool missing (`FileNotFoundError` from `subprocess.run`) -> `{}` + error message | E (`tests/test_meta5_kd6_exiftool.py`, `tests/test_baseline_metadata.py`) |
| ENV-3 | Not tested directly; covered by XFER-5 and EJ-4 | N/A |
| ENV-4 | `os.chflags` raising `AttributeError` is tolerated in move and copy paths (patch `os.chflags` with `side_effect=AttributeError`) | E (`tests/test_baseline_transfer.py`) |
| ENV-5 | `run.sh` smoke: `./run.sh --help` exits 0 (integration, needs `uv`) | I (`tests/test_baseline_safety_nfr.py`) |
| API | `__version__` equals `pyproject.toml`; checkout beats a stale install; unrelated `pyproject.toml` ignored; metadata without a checkout; fallback `0+unknown` | E (`tests/test_kd4_version.py`) |
| NFR-1 | with 50 groups, `subprocess.run` for exiftool is called exactly once | E (`tests/test_baseline_safety_nfr.py`) |
| NFR-2 | no flags beyond those in CLI-1, CLI-9 and CLI-10 (`--help` snapshot) | E (`tests/test_baseline_cli.py`) |
| NFR-3 | runtime has no third-party imports (static check on `core.py`/`__main__.py` imports vs stdlib list) | E (`tests/test_baseline_safety_nfr.py`) |
