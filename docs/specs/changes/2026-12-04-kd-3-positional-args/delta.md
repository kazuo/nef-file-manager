# Delta: KD-3

## Modified

- `CLI-2` (in `system/cli.md`): flags fill their own role; positionals fill the remaining roles in order (source, then target). An empty flag counts as not given; an empty positional keeps its slot and means the default (review, 2026-12-04). The old rule "flag wins over a positional for the same role" is removed: such a positional now fills the other role, or is an error (CLI-14).
- `CLI-12`: `-s SRC TGT` -> source `SRC`, target `TGT`. `[DEFECT]` -> `[BASELINE]`.

## Added

- `CLI-14`: if positionals remain after all roles are filled, the CLI MUST exit with status 2 and print `too many folders: ...` on stderr, without touching anything. [BASELINE]

## Tests (`tests/test_kd3_positional_args.py`)

| Req | Test case | Status |
|---|---|---|
| CLI-1/2/12 | `A B`, `-s A -t B`, long flags, `-s A B`, `B -s A`, `-t B A`, `A -t B` all give source A, target B | N |
| CLI-3 | `-s A` alone -> default target | N |
| CLI-14 | `-s A -t B C`, `-s A B C`, `-t B A C` -> exit 2, `too many folders` | N |
