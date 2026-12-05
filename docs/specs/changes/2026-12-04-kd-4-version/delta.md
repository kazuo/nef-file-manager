# Delta: KD-4

## Modified

- Python API (in `system/overview.md`): `__version__` is read from installed metadata, else `pyproject.toml`, else `0+unknown` (`nef_file_manager/_version.py`). Today: `0.1.0`.

## Tests (`tests/test_kd4_version.py`)

| Req | Test case | Status |
|---|---|---|
| API | `__version__` equals `pyproject.toml` `[project].version` | N |
| API | installed metadata takes precedence; nothing available -> `0+unknown` | N |
