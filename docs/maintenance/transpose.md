# Maintenance — transpose

## Exercise overview

The `transpose` exercise asks learners to transpose a matrix represented as a
list of strings. Rows of different lengths are padded: when a shorter row ends
but a longer row continues, the missing cell is filled with a space. The
reference implementation in `.meta/example.jq` uses jq's built-in `transpose`
(which pads short rows with `null`) together with two helper functions.

## Source of the anchor cases

All cases come from the upstream
[problem-specifications](https://github.com/exercism/problem-specifications/blob/main/exercises/transpose/canonical-data.json)
canonical dataset and are mirrored into `.meta/tests.toml`. The three named
cases are:

| Case | UUID | Input `lines` | Expected output |
|------|------|--------------|-----------------|
| empty string | 1b2bb8b6-45f7-4a37-9290-29b5c8700c2b | `[]` | `[]` |
| two characters in a row | ac4a9b56-39fc-4b0a-b89d-7a04d1b2c8cc | `["A1"]` | `["A","1"]` |
| two characters in a column | 15099148-6e35-4571-ab8a-b6a0049eda49 | `["A","1"]` | `["A1"]` |

## Regenerating the test file

```
./bin/configlet sync --update --tests include --exercise transpose
./bin/configlet generate --exercise transpose
```

The generated header line (`# generated on …`) will reflect the current
timestamp; this is the only expected difference between two successive
generations.

## Reference implementation — readability improvement

### Diff

```diff
-# trim nulls from the end of an array
+# Drop nulls from the end of an array.
+# After jq's `transpose`, a trailing null means the original row ended before
+# this column, so there is no character to contribute (the output row is shorter).
 def rtrim_nulls:
     if .[-1] == null
     then .[:-1] | rtrim_nulls
     else .
     end;

-# Input is an array of codepoints and nulls.
-# Trim trailing nulls. Other nulls become spaces.
+# Convert a transposed column (codepoints + nulls) back to a string.
+# Two kinds of null can appear after `transpose`:
+#   - trailing null  → original row was absent at this column; drop it (rtrim_nulls)
+#   - interior null  → a shorter row ended, but a longer row continues; the spec
+#                      requires a space here, so we substitute codepoint 32 (`. // 32`)
 def restringify:
-    rtrim_nulls | map(. // 32) | implode;
+    rtrim_nulls       # remove cells beyond the original row's end
+    | map(. // 32)    # interior gaps become space (codepoint 32)
+    | implode;

 .lines | map(explode) | transpose | map(restringify)
```

### What was changed and why it helps

**One concrete readability improvement:** the original comments described
*what* each step did (`"Trim trailing nulls. Other nulls become spaces."`) but
did not explain *why* there are two different kinds of `null` and why each
must be treated differently.

After jq's `transpose` builtin pads jagged rows with `null`, a cell can be
`null` for two distinct reasons:

1. **Trailing null** — the original row simply ended; this column position has
   no character at all. The output row for this column must be *shorter*, so
   the null is dropped (`rtrim_nulls`).
2. **Interior null** — a shorter row ended before a longer row in the same
   column. The specification says the gap must be filled with a space (U+0020,
   codepoint 32). The expression `. // 32` replaces the `null` with 32.

Without this distinction a learner reading the reference sees `// 32` and may
wonder why 32 is special and why some nulls disappear while others become
spaces. The expanded comments make the invariant explicit and directly
reference the specification requirement ("the spec requires a space here").

The entry point `.lines | map(explode) | transpose | map(restringify)` is
unchanged; return types, ordering, and error behaviour are identical.

## Behavioral baseline

Verified with `bin/validate_one_exercise exercises/practice/transpose` after
the improvement:

| Case | Input | Expected | Result |
|------|-------|----------|--------|
| empty string | `{"lines":[]}` | `[]` | ✅ ok |
| two characters in a row | `{"lines":["A1"]}` | `["A","1"]` | ✅ ok |
| two characters in a column | `{"lines":["A","1"]}` | `["A1"]` | ✅ ok |
| … (12 cases total) | | | ✅ all ok |

## Files generated vs. maintained by hand

| File | Status |
|------|--------|
| `test-transpose.bats` | **Generated** — do not edit by hand; regenerate with `configlet generate` |
| `.meta/example.jq` | **Maintained by hand** — the reference implementation |
| `.meta/tests.toml` | **Maintained by hand** — which canonical cases are enabled |
| `.docs/instructions.md` | **Generated** from problem-specifications |
| `transpose.jq` | **Learner file** — do not modify |
