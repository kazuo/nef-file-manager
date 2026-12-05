# CLI

Baseline at commit `1f8a6df`. Conventions: `../README.md`.

```
python -m nef_file_manager [source] [target] [-s SOURCE] [-t TARGET] [-c|--copy] [-e|--eject]
```

## Requirements

- CLI-1 `source` and `target` are optional positionals. `-s/--source` and `-t/--target` are alternatives. [BASELINE]
- CLI-2 Flags fill their own role; positional folders then fill the remaining roles in order (source, then target). An empty flag (`-s ""`) counts as not given; an empty positional keeps its place and means "use the default" (so `nef "$SRC" "$TGT"` with `SRC` unset never shifts `TGT` into the source role). Examples: `-s A B` and `-t B A` -> source A, target B. [BASELINE] (fixed KD-3)
  - Why: filling gaps instead of rejecting a mix of flags and positionals makes `-s /Volumes/NIKON ~/RAW` do what it reads as. Leftover folders exit 2, argparse's usage-error code.
- CLI-3 If no source is given, source MUST default to `~/Pictures/Nikon Transfer 2` and print `Using default source folder: <path>`. If no target is given, target MUST default to `~/Pictures/RAW` and print `Using default target folder: <path>`. [BASELINE]
- CLI-4 `~` in supplied paths MUST be expanded. Leading/trailing whitespace in supplied paths MUST NOT be stripped. [BASELINE]
- CLI-5 If a **supplied** source does not exist (never the default, KD-12), and the supplied source string does not end with a space, the CLI MUST retry with one trailing space appended (Nikon volume names such as `/Volumes/NIKON `). If that exists it is used. [BASELINE]
- CLI-6 If the source still does not exist, the CLI MUST print `Error: Source folder <repr(path)> does not exist.` and exit with status 1, without touching the target. [BASELINE]
- CLI-7 If the target does not exist, the CLI MUST print `Target folder '<path>' does not exist. Creating it...` and create it with parents. [BASELINE]
- CLI-8 Source and target MUST be resolved (`Path.resolve()`, symlinks followed) before use, and printed as `Source: <abs>` and `Target: <abs>`. [BASELINE]
- CLI-9 `-c/--copy` selects copy mode; otherwise move mode. [BASELINE]
- CLI-10 `-e/--eject` MUST call eject on the resolved source after organizing finishes, in both move and copy mode, **only if the run is complete** (OUT-4). Otherwise it MUST print `Not ejecting: <n> file(s) were not imported.` and not eject. [BASELINE] (fixed KD-7)
  - Why: one rule in both move and copy mode: ejecting deletes nothing, but it signals "done", and that is when people format the card.
- CLI-11 Exit status MUST be 1 if the run is incomplete (OUT-4), and 0 otherwise. CLI-6 and CLI-13 also exit 1. [BASELINE] (fixed KD-7)
- CLI-13 After resolution (CLI-8), if the source equals the target or is inside it, the CLI MUST print `Error: Source folder '<src>' is inside target folder '<tgt>'.` and exit with status 1 without calling `organize_raw_files` or eject. [BASELINE] (fixed KD-1)
- CLI-12 Mixing `-s` with a single positional: the positional fills the `target` role (CLI-2). [BASELINE] (fixed KD-3)
- CLI-14 If positional folders remain after all roles are filled (e.g. `-s A -t B C`), the CLI MUST exit with status 2 and print `too many folders: ...` on stderr, without touching anything. [BASELINE]

## Tests (`tests/test_cli.py`)

| Req | Test case | Status |
|---|---|---|
| CLI-1 | positional `src tgt` and flags `-s src -t tgt` and `--source/--target` all reach `organize_raw_files` with the same resolved paths | E (`tests/test_baseline_cli.py`) |
| CLI-2/12 | `A B`, `-s A -t B`, long flags, `-s A B`, `B -s A`, `-t B A`, `A -t B` -> source A, target B; `-s A` -> default target | E (`tests/test_kd3_positional_args.py`) |
| CLI-2 | `-s "" A B` -> source A, target B; `"" B` -> default source, target B; `A ""` -> default target | E (`tests/test_kd3_positional_args.py`) |
| CLI-14 | `-s A -t B C`, `-s A B C`, `-t B A C` -> exit 2, `too many folders`; organize not called, no folder created | E (`tests/test_kd3_positional_args.py`) |
| CLI-3 | no args: defaults used (patch `Path.home` to `tmp_path`; pre-create default source); both "Using default ..." messages printed | E (`tests/test_baseline_cli.py`) |
| CLI-4 | `~/x` expanded; path with leading/trailing spaces is not stripped (real dir with trailing space in name) | E (`tests/test_baseline_cli.py` + existing) |
| CLI-5 | real dir `tmp_path/"NIKON "`, user passes `.../NIKON` -> source resolves to the spaced dir | E (`test_main_source_with_trailing_space_fallback`, real dir) |
| CLI-5 | default source missing + a `" "` folder in cwd -> exit 1, not used | E (`tests/test_kd12_kd13.py`) |
| CLI-6 | nonexistent source -> `SystemExit(1)`, message uses `repr`, target dir NOT created, `organize_raw_files` not called | E (`tests/test_baseline_cli.py` + existing) |
| CLI-7 | missing target is created with parents; message printed | E (`tests/test_baseline_cli.py`) |
| CLI-8 | symlinked source/target are resolved; `Source:`/`Target:` lines printed | E (`tests/test_baseline_cli.py`) |
| CLI-9 | `-c`/`--copy` -> `copy_only=True`; absent -> `False` | E (`tests/test_baseline_cli.py`) |
| CLI-10 | `-e` calls `eject_volume(resolved_source)` after `organize_raw_files` (assert call order); absent -> not called; works with and without `--copy`; called even if organize processed nothing | E (`tests/test_baseline_cli.py`) |
| CLI-10/11 | incomplete run -> exit 1, eject not called (asserted), `Not ejecting` message; incomplete without `-e` -> exit 1; complete -> eject called, no exit | E (`tests/test_kd7_kd9_result.py`) |
| CLI-13 | source inside target -> `SystemExit(1)`, error message, organize and eject not called; target inside source -> organize called | E (`tests/test_kd1_source_target_overlap.py`) |
| CLI-help | `--help` exits 0 and lists all options | E (`tests/test_baseline_cli.py`) |
