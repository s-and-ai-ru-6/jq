# R07-T054 Check Report — transpose

## Summary

**Result:** ALL CHECKS PASSED

| Check | Result |
|-------|--------|
| Learner stub unsolved | ✅ |
| TAP guard: zero-test run rejected | ✅ |
| TAP guard: failing test run rejected | ✅ |
| All 12 Bats cases passed (plan=12) | ✅ |
| Anchor: empty string | ✅ |
| Anchor: two characters in a row | ✅ |
| Anchor: two characters in a column | ✅ |
| Working tree unchanged (except committed improvement) | ✅ |
| Stub still unsolved after checks | ✅ |

## Anchor Case Results

| Case | Input | Expected | Actual | Status |
|------|-------|----------|--------|--------|
| empty string | `{"lines": []}` | `[]` | `[]` | PASS |
| two characters in a row | `{"lines": ["A1"]}` | `["A","1"]` | `["A","1"]` | PASS |
| two characters in a column | `{"lines": ["A", "1"]}` | `["A1"]` | `["A1"]` | PASS |

## All Enabled Cases

- empty string
- two characters in a row
- two characters in a column
- simple
- single line
- first line longer than second line
- second line longer than first line
- mixed line length
- square
- rectangle
- triangle
- jagged triangle

## Tool Versions

| Tool | Version |
|------|---------|
| python | 3.15.2 (main, Oct 25 2026, 16:57:51) [Clang 21.0.0 (clang-2100.3.34.2)] |
| jq | jq-1.8.2 |
| bats | Bats 1.14.0 |
| bash | GNU bash, version 5.3.20(1)-release (aarch64-apple-darwin27.0.0) |
| git | git version 2.56.1 |
| ggrep | ggrep (GNU grep) 3.12 |

## Notes

- `check.py` copies the exercise (including dotfiles) into a tmpdir and substitutes
  `.meta/example.jq` → `transpose.jq` before running `bin/validate_one_exercise`.
- The working tree is never rewritten; only the tmpdir copy is modified.
- `work/R07-T054/` is noted as removable before any later upstream PR.
