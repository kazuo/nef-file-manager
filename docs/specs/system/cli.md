# CLI

Baseline at commit `1f8a6df`. Conventions: `../README.md`.

```
python -m nef_file_manager [source] [target] [-s SOURCE] [-t TARGET] [-c|--copy] [-e|--eject]
```

## Requirements

- CLI-1 `source` and `target` are optional positionals. `-s/--source` and `-t/--target` are alternatives. [BASELINE]
- CLI-2 When both a flag and a positional are given for the same role, the flag wins. [BASELINE]
- CLI-3 If no source is given, source MUST default to `~/Pictures/Nikon Transfer 2` and print `Using default source folder: <path>`. If no target is given, target MUST default to `~/Pictures/RAW` and print `Using default target folder: <path>`. [BASELINE]
- CLI-4 `~` in supplied paths MUST be expanded. Leading/trailing whitespace in supplied paths MUST NOT be stripped. [BASELINE]
- CLI-5 If the source does not exist, and the supplied source string does not end with a space, the CLI MUST retry with one trailing space appended (Nikon volume names such as `/Volumes/NIKON `). If that exists it is used. Note: this also runs when no source was given and the default is missing, trying a folder named `" "` in the current directory. [BASELINE]
- CLI-6 If the source still does not exist, the CLI MUST print `Error: Source folder <repr(path)> does not exist.` and exit with status 1, without touching the target. [BASELINE]
- CLI-7 If the target does not exist, the CLI MUST print `Target folder '<path>' does not exist. Creating it...` and create it with parents. [BASELINE]
- CLI-8 Source and target MUST be resolved (`Path.resolve()`, symlinks followed) before use, and printed as `Source: <abs>` and `Target: <abs>`. [BASELINE]
- CLI-9 `-c/--copy` selects copy mode; otherwise move mode. [BASELINE]
- CLI-10 `-e/--eject` MUST call eject on the resolved source after organizing finishes, in both move and copy mode, regardless of how many files transferred. [DEFECT] (KD-7)
- CLI-11 Exit status is 0 on completion even if some files failed or were skipped. Non-zero only for: CLI-6 (exit 1), argparse usage errors (exit 2), and an unhandled filesystem error during the run, which aborts with a traceback (exit 1, no summary, no eject). [DEFECT] (KD-7: no success signal; the traceback is a separate defect, recorded as KD-11)
- CLI-12 Mixing `-s` with a single positional: the positional fills the `source` slot, not `target`. See KD-3. [DEFECT]

## Tests (`tests/test_cli.py`)

| Req | Test case | Status |
|---|---|---|
| CLI-1 | positional `src tgt` and flags `-s src -t tgt` and `--source/--target` all reach `organize_raw_files` with the same resolved paths | N |
| CLI-2 | flag + positional for same role: flag wins | N |
| CLI-3 | no args: defaults used (patch `Path.home` to `tmp_path`; pre-create default source); both "Using default ..." messages printed | N |
| CLI-4 | `~/x` expanded; path with leading/trailing spaces is not stripped (real dir with trailing space in name) | N (existing `test_main_source_without_strip` is mock-only) |
| CLI-5 | real dir `tmp_path/"NIKON "`, user passes `.../NIKON` -> source resolves to the spaced dir | N (existing `test_main_source_with_trailing_space_fallback` mocks `Path`; replace) |
| CLI-6 | nonexistent source -> `SystemExit(1)`, message uses `repr`, target dir NOT created, `organize_raw_files` not called | E partial (`test_main_source_not_found_with_repr` patches `sys.exit`, so execution continues; replace with `pytest.raises(SystemExit)`) |
| CLI-7 | missing target is created with parents; message printed | N |
| CLI-8 | symlinked source/target are resolved; `Source:`/`Target:` lines printed | N |
| CLI-9 | `-c`/`--copy` -> `copy_only=True`; absent -> `False` | N |
| CLI-10 | `-e` calls `eject_volume(resolved_source)` after `organize_raw_files` (assert call order); absent -> not called; works with and without `--copy`; called even if organize processed nothing | N |
| CLI-11 | exit status 0 when `organize_raw_files` reports failures (documents KD-7) | N, KD-7 |
| CLI-11 | argparse usage error -> exit 2; filesystem error mid-run (e.g. a file where the year folder should be) -> traceback, exit 1, eject not called | N |
| CLI-12 | `-s SRC TGT` -> target is the default, not `TGT` (documents KD-3) | N, KD-3 |
| CLI-help | `--help` exits 0 and lists all options | N |
