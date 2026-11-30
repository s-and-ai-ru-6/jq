# R07-T052 Evidence Report (`spiral-matrix`)

## Summary

- Exercise: `spiral-matrix`
- Executed Bats cases via `bin/validate_one_exercise`: **6**
- Anchor cases verified: `empty spiral`, `trivial spiral`, `spiral of size 2`
- Learner stub unsolved in working tree: `True`
- Working tree hashes unchanged before/after: `True`
- Two fresh test generations match after `# generated on <timestamp>` normalization: `True`
- Regenerated tests match checked-in `test-spiral-matrix.bats`: `True`

## Inputs, Expected vs. Actual Results

| Case | Anchor | Input | Expected | Actual | Status |
| --- | --- | --- | --- | --- | --- |
| `empty spiral` | yes | `{"size": 0}` | `[]` | `[]` | PASS |
| `trivial spiral` | yes | `{"size": 1}` | `[[1]]` | `[[1]]` | PASS |
| `spiral of size 2` | yes | `{"size": 2}` | `[[1, 2], [4, 3]]` | `[[1, 2], [4, 3]]` | PASS |
| `spiral of size 3` | no | `{"size": 3}` | `[[1, 2, 3], [8, 9, 4], [7, 6, 5]]` | `[[1, 2, 3], [8, 9, 4], [7, 6, 5]]` | PASS |
| `spiral of size 4` | no | `{"size": 4}` | `[[1, 2, 3, 4], [12, 13, 14, 5], [11, 16, 15, 6], [10, 9, 8, 7]]` | `[[1, 2, 3, 4], [12, 13, 14, 5], [11, 16, 15, 6], [10, 9, 8, 7]]` | PASS |
| `spiral of size 5` | no | `{"size": 5}` | `[[1, 2, 3, 4, 5], [16, 17, 18, 19, 6], [15, 24, 25, 20, 7], [14, 23, 22, 21, 8], [13, 12, 11, 10, 9]]` | `[[1, 2, 3, 4, 5], [16, 17, 18, 19, 6], [15, 24, 25, 20, 7], [14, 23, 22, 21, 8], [13, 12, 11, 10, 9]]` | PASS |

## Tool Versions

- `python3_check`: `Python 3.9.6`
- `python3_generator`: `Python 3.15.2`
- `jq`: `jq-1.8.2`
- `bats`: `Bats 1.14.0`
- `bash`: `GNU bash, version 5.3.20(1)-release (aarch64-apple-darwin27.0.0)`
- `git`: `git version 2.56.1`
- `jinja2`: `3.1.6`
- `gnu_grep`: `ggrep (GNU grep) 3.12`
- `configlet`: `4.0.3`

## Validator Output

```text
Processing spiral-matrix
1..6
ok 1 empty spiral
ok 2 trivial spiral
ok 3 spiral of size 2
ok 4 spiral of size 3
ok 5 spiral of size 4
ok 6 spiral of size 5
```
