# Delta: KD-4

## Modified

- Python API (in `system/overview.md`): `__version__` is read from the adjacent `pyproject.toml` if its `[project].name` is `nef-file-manager`, else installed metadata, else `0+unknown` (`nef_file_manager/_version.py`). Today: `0.1.0`.

## Tests (`tests/test_kd4_version.py`)

| Req | Test case | Status |
|---|---|---|
| API | `__version__` equals `pyproject.toml` `[project].version` | N |
| API | checkout beats a stale install; unrelated `pyproject.toml` ignored; metadata used without a checkout; nothing available -> `0+unknown` | N |
