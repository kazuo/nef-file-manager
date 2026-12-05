# KD-4: two different version numbers

- **Kind**: bug fix (KD-4)
- **Status**: done (2026-12-04)
- **Affects**: `system/overview.md`, `known-defects.md`

## Why

`nef_file_manager.__version__` said `1.0.0` while `pyproject.toml` said `0.1.0`.

## What changes

`pyproject.toml` is the only place the version is written. `__version__` comes from the installed package metadata if the package is installed, otherwise from `pyproject.toml` in the source checkout (the normal case today: the project has no build system, so `uv run` doesn't install it), and `0+unknown` if neither is available.

## Decisions

- Keep `0.1.0` (the packaging version). `1.0.0` only ever existed in `__init__.py`.
- No build backend added just for this: it would change `uv.lock` and how `run.sh --frozen` behaves.
