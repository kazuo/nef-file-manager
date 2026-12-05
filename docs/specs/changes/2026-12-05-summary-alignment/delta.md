# Delta: summary alignment

## Modified

- `OUT-1` (in `system/transfer.md`): each summary line is the label padded to 23 characters followed by the value, so all values line up (`SUMMARY_LABEL_WIDTH` in `core.py`).

## Tests

| Req | Test case | Status |
|---|---|---|
| OUT-1 | every `label: value` line of the summary has its value at column 23, move and copy | N (`tests/test_baseline_transfer.py`) |
| OUT-1 | 37 existing summary-line assertions re-padded to the new column | updated |
