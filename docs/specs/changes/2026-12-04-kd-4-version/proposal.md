# KD-4: two different version numbers

- **Kind**: bug fix (KD-4)
- **Status**: done (2026-12-04)
- **Affects**: `system/overview.md`, `known-defects.md`

## Why

`nef_file_manager.__version__` said `1.0.0` while `pyproject.toml` said `0.1.0`.

## What changes

`pyproject.toml` is the only place the version is written. `__version__` comes from the `pyproject.toml` next to the package if it belongs to this project (`name = "nef-file-manager"`), which is the normal case today because the project has no build system and `uv run` doesn't install it. Otherwise it comes from installed package metadata, and `0+unknown` if neither is available.

Review (2026-12-04): the checkout is preferred over metadata so that a stale install elsewhere on `sys.path` can't misreport the running code, and the name check stops an unrelated parent `pyproject.toml` from being used.

## Decisions

- Keep `0.1.0` (the packaging version). `1.0.0` only ever existed in `__init__.py`.
- No build backend added just for this: it would change `uv.lock` and how `run.sh --frozen` behaves.
