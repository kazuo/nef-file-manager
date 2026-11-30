# NEF File Manager: Test Specification (baseline v1)

Companion to `SPEC.md`. Goal: pin down today's behavior tightly enough that refactoring is safe. Every requirement ID in SPEC.md appears below.

## 1. Strategy

### 1.1 Layers

| Layer | Marker | What it uses | Purpose |
|---|---|---|---|
| **Unit** | (none) | Pure functions, `monkeypatch`/`mock` for subprocess | Fast, logic-level (DATE, GRP, EJ) |
| **Filesystem** | (none) | Real files in `tmp_path`; `get_batch_exif` replaced by a fake | The pipeline's real behavior with no mocks of `Path`/`shutil` |
| **CLI** | (none) | `main()` driven via `monkeypatch.setattr(sys, "argv", ...)`, real `tmp_path` dirs, `organize_raw_files`/`eject_volume` stubbed | Argument handling and exit codes |
| **Integration** | `@pytest.mark.integration` | Real `exiftool` and `rsync` on generated files; skipped if the tools are absent | Contract with external tools |
| **Characterization of defects** | `@pytest.mark.known_defect("KD-n")` | As needed | Pin buggy behavior; flips when fixed |

Register markers in `pyproject.toml` (`[tool.pytest.ini_options] markers = [...]`); default run excludes nothing, CI MAY add `-m "not integration"`.

### 1.2 Principles
1. **Prefer real filesystem over mocking `Path`.** Existing tests patch `Path.exists`/`Path.mkdir`/`Path.resolve`, which tests the mocks more than the code and breaks under refactoring. New tests use `tmp_path`. Existing mock-heavy tests are to be replaced (see section 5).
2. **Assert on outcomes** (files on disk, return values, exit code), then on output text only where SPEC pins the message.
3. **Output assertions use `capsys`**, not patching `print`.
4. **No test may touch the real home directory, `/Volumes`, or run a real `diskutil`.** Patch `Path.home` for default-folder tests; patch `subprocess.run` for eject.
5. **Characterization tests for defects assert today's behavior** and carry the marker. When a defect is fixed, the test is rewritten to assert the desired behavior (see SPEC-GUIDE).
6. **Behavior-preserving refactors must not require editing tests** except those for `KD` items or marked `[OPEN]`.

### 1.3 Shared fixtures (`tests/conftest.py`)

- `make_tree(root, spec)`: create files from a list of relative paths (content = the relative path, so contents are traceable). Returns `root`.
- `fake_exif(date_by_stem=None, default="2023:07:15 10:00:00")`: returns a replacement for `get_batch_exif` mapping each requested path to `{"CreateDate": ...}`; unknown stems can map to `None` (omitted) or `{}` (no date).
- `tree_listing(root)`: sorted relative file paths, for whole-tree assertions.
- `fixed_clock`: patches `time.time` where timing output is asserted.

## 2. Requirement coverage matrix

Legend: **E** = covered by an existing test (file::name), **N** = new test to write, **I** = integration, **KD** = characterization of a defect.

### 2.1 Environment
| Req | Test case | Status |
|---|---|---|
| ENV-1 | `requires-python` in `pyproject.toml` is `>=3.13` (metadata test) | N |
| ENV-2/META-4 | exiftool missing (`FileNotFoundError` from `subprocess.run`) -> `{}` + error message | N |
| ENV-3 | Not tested directly; covered by XFER-5 and EJ-4 | N/A |
| ENV-4 | `os.chflags` raising `AttributeError` is tolerated in move and copy paths (patch `os.chflags` with `side_effect=AttributeError`) | N |
| ENV-5 | `run.sh` smoke: `./run.sh --help` exits 0 (integration, needs `uv`) | I |

### 2.2 CLI (`tests/test_cli.py`)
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
| CLI-12 | `-s SRC TGT` -> target is the default, not `TGT` (documents KD-3) | N, KD-3 |
| CLI-help | `--help` exits 0 and lists all options | N |

### 2.3 Discovery
| Req | Test case | Status |
|---|---|---|
| DISC-1 | nested dirs, mixed extensions and a dotfile are all indexed (observed via which are left vs moved) | N |
| DISC-2 | `_Rejected/` at top level and nested (`a/_Rejected/b/X.NEF`) untouched; `_rejected` (wrong case) and `my_Rejected` ARE processed | N (existing commit `d08b1b4` has no test) |
| DISC-3 | empty source -> prints `No files found to organize.`, no summary, no exception | N |

### 2.4 Grouping
| Req | Test case | Status |
|---|---|---|
| GRP-1 | `A.NEF`+`A.JPG` same group (one metadata lookup, both move); same stem in two directories = two groups; `E.NEF` and `e.jpg` = two groups | N |
| GRP-2 | priority: for each pair (NEF over JPG, JPG over HIF, HIF over MOV, NEF over MOV) assert `get_batch_exif` receives the higher-priority file (spy on the fake); `.nef` lowercase works | N |
| GRP-3 | `D.txt`, `G.jpeg`, `C.Nef`, `.DS_Store`, lone `B.xmp` left in place, no output about them | N |
| GRP-4 | only non-primary files -> prints `No RAW/Image files found in groups.`, no summary, `get_batch_exif` not called | N |
| GRP-5 | `B.xmp` with `B.NEF` travels; `B.NEF.xmp` does not | N |

### 2.5 Metadata (`get_batch_exif`)
| Req | Test case | Status |
|---|---|---|
| META-1 | one `subprocess.run` call; argv is `['exiftool','-j','-CreateDate','-DateTimeOriginal','-ModifyDate', *paths]` | N (existing success test checks result only) |
| META-1 | empty list -> `{}` and `subprocess.run` not called | N |
| META-2 | result keyed by `SourceFile`; item without it dropped | E partial (`test_get_batch_exif_success`); add dropped-item case |
| META-3 | message printed with group count | N |
| META-4 | `CalledProcessError`, `FileNotFoundError`, invalid JSON each -> `{}` and printed error; full pipeline then prints summary with 0 transferred and leaves all files | N |
| META-5 | exiftool exit code 1 with partial valid stdout -> currently `{}` | N, OPEN |
| META | real `exiftool` on a generated JPEG with known `CreateDate` returns matching `SourceFile` key and date | I |

### 2.6 Date selection (`get_image_datetime`)
| Req | Test case | Status |
|---|---|---|
| DATE-1 | CreateDate wins when all three present and differ | N |
| DATE-1 | fallback to `DateTimeOriginal` | E (`test_get_image_datetime_fallback`) |
| DATE-1 | invalid `CreateDate` + valid `ModifyDate` -> ModifyDate used | N |
| DATE-1 | `{}`/only unrelated keys -> `None` | N |
| DATE-2 | list value uses first element; `+02:00` suffix and `.123` sub-seconds ignored; value shorter than 19 chars -> `None`; non-string (`None`, int) -> falls through without raising | N |
| DATE-3 | all invalid -> `None` (`0000:00:00 00:00:00`, `"invalid format"`) | E partial (`test_get_image_datetime_invalid`) + N |
| basic | valid CreateDate | E (`test_get_image_datetime_valid`) |

### 2.7 Destination (`create_folder`)
| Req | Test case | Status |
|---|---|---|
| DEST-1/2 | real `tmp_path`: returns `<base>/2023/2023-07-15`, dirs exist | N (existing `test_create_folder` is mock-only; replace) |
| DEST-3 | first call `created=True`; second call same date `False`; new date in existing year `True`; new year `True` | N |
| DEST-3 | year folder pre-exists, date does not -> `True`; date pre-exists -> `False` and no "Creating new folder" output | N |
| DEST-4 | no date -> `(None, False)`, nothing created under base | N |
| DEST | single-digit month/day zero-padded; Dec 31 23:59:59 stays in its own day | N |

### 2.8 Transfer
| Req | Test case | Status |
|---|---|---|
| XFER-1 | primary missing from metadata: message printed, whole group (all members) untouched, other groups still processed | N |
| XFER-2 | metadata with invalid/no date: group untouched, no message (documents KD-9) | N, KD-9 |
| XFER-3 | group of NEF+JPG+xmp lands in one date folder with the same filenames; two dates split across two folders | N |
| XFER-4 | `Moving:` / `Copying:` messages | N |
| XFER-5 | move: source gone, dest content equal, `os.chflags` called on source | E partial (`test_transfer_single_file_move` mocks `shutil.move`; replace with real fs) |
| XFER-5 | copy: source still present, dest content equal; rsync argv is `['rsync','-ah',src,dest]` | E partial (`test_transfer_single_file_copy_rsync`) + I (real rsync) |
| XFER-6 | dest exists with different content -> replaced (move and copy); read-only/immutable dest replaced | N |
| XFER-7 | rsync `CalledProcessError` -> returns False, error printed, subsequent files still transferred; `shutil.move` raising -> False | N |
| XFER-8 | empty source dirs remain after move | N |
| XFER-9 | processing order does not matter to outcome (no assertion on order) | N/A |
| KD-1 | source inside `target/2023/2023-07-15`, move mode -> file destroyed (assert not exists) | N, KD-1 |
| KD-1 | same in copy mode | N, KD-1 |
| KD-2 | `100/A.NEF` and `101/A.NEF` same date -> single `A.NEF` with content of the later one processed; document order dependence | N, KD-2 |
| KD-8 | existing dest + rsync failure -> dest deleted, source intact | N, KD-8 |
| KD-10 | `._A.NEF` next to `A.NEF`: record current behavior with fake exiftool (ends up in the date folder, as it is a primary of its own group) | N, KD-10 |

### 2.9 Summary / output
| Req | Test case | Status |
|---|---|---|
| OUT-1 | summary contains `ORGANIZATION SUMMARY`, group count, files count, folders created, three phase lines, total; use `fixed_clock` for durations | N |
| OUT-1 | counts: 2 groups with 3 files each, one group skipped for metadata -> groups processed counts all primaries (including the skipped one), files = successful transfers, folders = new date folders | N |
| OUT-2 | `Copied` wording in copy mode; `Moved` in move mode (`Files copied:`/`Files moved:`) | N |
| OUT-3 | no summary on DISC-3 and GRP-4 paths | N (see DISC-3, GRP-4) |

### 2.10 Eject
| Req | Test case | Status |
|---|---|---|
| EJ-1 | nearest mount wins; path itself a mount; resolves to `/` | E partial (`test_get_mount_point`); add path-itself and `None` (all `ismount` False, loop terminates at root) | 
| EJ-2 | no mount point -> message, `subprocess.run` not called | N |
| EJ-3 | mount `/` or `/System/Volumes/Data` -> not-external message, no `diskutil` | N |
| EJ-4 | `/Volumes/X` mount: argv `['diskutil','eject','/Volumes/X']`; rc 0 -> success message | E (`test_eject_volume_success`; add message assertion) |
| EJ-4 | rc != 0 -> `Failed to eject volume: <stderr>`, no raise | N |

### 2.11 Safety, NFR
| Req | Test case | Status |
|---|---|---|
| SAFE-1 | copy mode on a full tree: source tree byte-identical afterward (snapshot compare), except KD-1 | N |
| SAFE-2 | one failing file does not stop or roll back others (XFER-7) | N |
| SAFE-3 | `_Rejected` never touched in move and copy modes (DISC-2) | N |
| SAFE-4 | expected-failing: `xfail(strict=True)` tests asserting desired behavior for KD-1, KD-2, KD-8. They give a ready-made definition of done for the fixes | N |
| NFR-1 | with 50 groups, `subprocess.run` for exiftool is called exactly once | N |
| NFR-2 | no flags beyond those in CLI-1 (`--help` snapshot) | N |
| NFR-3 | runtime has no third-party imports (static check on `core.py`/`__main__.py` imports vs stdlib list) | N |

### 2.12 Known defects without dedicated tests above
| ID | Test case | Status |
|---|---|---|
| KD-4 | `__version__` vs `pyproject` version: currently differ (marked `xfail(strict=True)` asserting equality) | N |
| KD-5 | `.Nef`, `.jpeg`, `.heic`, `.dng` groups left untouched (characterization) | N |
| KD-6 | not reproducible in unit tests; integration `slow` test with ~50k generated paths MAY be added later; until then argv size is only asserted via NFR-1 | gap |
| KD-7 | `organize_raw_files` returns `None`; CLI exit 0 with failures; eject still called | N |

## 3. End-to-end scenario tests (filesystem layer)

These use the SPEC section 8 tree and are the main refactoring safety net.

1. **E2E-1 happy path, move**: spec example; assert exact resulting tree (both source and target) and summary numbers.
2. **E2E-2 happy path, copy**: same input; source unchanged, target identical to E2E-1.
3. **E2E-3 re-run idempotency (copy)**: run twice; second run gives the same target tree, no errors, `folders created: 0`.
4. **E2E-4 mixed failures**: one group without date, one without metadata, one with failing transfer (patched); remaining groups complete; summary numbers match.
5. **E2E-5 integration**: generate real JPEGs, set `CreateDate` with `exiftool`, run the true pipeline with real rsync, assert layout.

## 4. Test data

- Generated in `tmp_path`; no committed binaries. Integration JPEGs are produced with a minimal valid JPEG byte string plus `exiftool -CreateDate=...` (skip if unavailable).
- Dates to include: normal day, midnight boundary (`2023:12:31 23:59:59`, `2024:01:01 00:00:00`), single-digit month/day, leap day `2024:02:29`, timezone-suffixed value, list-valued value.

## 5. Plan for existing tests

| Test | Action |
|---|---|
| `test_get_batch_exif_success` | Keep; extend (META-1 argv, dropped item) |
| `test_get_image_datetime_valid/fallback/invalid` | Keep |
| `test_create_folder` | Replace with real-fs version (patches `get_image_datetime`, `Path.exists`, `Path.mkdir`) |
| `test_transfer_single_file_move` | Replace with real-fs version (mocks `shutil.move`) |
| `test_transfer_single_file_copy_rsync` | Keep as unit; add real-fs/integration companion |
| `test_get_mount_point`, `test_eject_volume_success` | Keep; extend |
| `test_main_source_not_found_with_repr` | Replace: it patches `sys.exit`, so code keeps running past the exit, which hides bugs |
| `test_main_source_with_trailing_space_fallback`, `test_main_source_without_strip` | Replace with real directories (they patch `Path.exists`/`resolve` with a call-order-dependent `side_effect`, brittle under refactor) |

## 6. Exit criteria for the baseline

1. Every requirement ID in SPEC.md has at least one test (or an explicit "gap" row above).
2. All `KD-n` have a marked characterization test, and `SAFE-4`/KD-1/2/8 have strict-xfail desired-behavior tests.
3. E2E-1 to E2E-4 pass without mocking `Path`, `shutil`, or `os`.
4. Line coverage of `core.py` and `__main__.py` >= 95% (`pytest --cov`; add `pytest-cov` to the dev group). Branch coverage reported, not gated.
5. Only after 1-4 are met does refactoring start. Open `[OPEN]` items need an owner decision first or remain pinned as-is.

## 7. Suggested order of work

1. `conftest.py` fixtures + marker registration.
2. Pure-logic tests (DATE, GRP via the pipeline, EJ).
3. Filesystem pipeline tests and E2E-1 to E2E-4.
4. CLI tests (replace the three mock-heavy ones).
5. Defect characterization + strict-xfail tests.
6. Integration tests with real `exiftool`/`rsync`.
