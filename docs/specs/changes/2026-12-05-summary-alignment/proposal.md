# Summary values aligned in one column

- **Kind**: change (output formatting)
- **Status**: done (2026-12-05)
- **Affects**: `system/transfer.md` (OUT-1)

## Why

In the `ORGANIZATION SUMMARY` block, values started in column 21, 22 or 23 depending on the line: "Files moved/copied" was one column left of most lines, and "File groups processed" and "Files already present" one column right. Owner asked for it to be fixed (2026-12-05).

## What changes

Every `<label>: <value>` line pads the label to 23 characters (the longest label, `File groups processed:`, plus one space), so all values start in the same column:

```
File groups processed: 1
Files copied:          1
Files already present: 0
Result:                complete
```

Only whitespace changes; labels, values and line order are unchanged. Anything that parses the summary by splitting on `:` is unaffected.
