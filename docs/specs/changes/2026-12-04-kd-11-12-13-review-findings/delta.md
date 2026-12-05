# Delta: KD-11, KD-12, KD-13

## Modified

- `CLI-5` (in `system/cli.md`): the trailing-space retry applies only to a **supplied** source, never to the default.
- `DATE-2` (in `system/metadata.md`): an empty list value falls through to the next field.
- KD-11 is covered by `OUT-5` (in `system/transfer.md`).

## Tests (`tests/test_kd12_kd13.py`)

| Req | Test case | Status |
|---|---|---|
| CLI-5 | no args, default source missing, a `" "` folder in cwd -> exit 1 with the default path in the error, organize not called | N |
| DATE-2 | `{"CreateDate": [], "ModifyDate": ...}` -> ModifyDate; `{"CreateDate": []}` -> None | N |
