# R07-T060 Verification Report

## Tool Versions

- `git`: `git version 2.54.0 (Apple Git-157)`
- `jq`: `jq-1.8.2`
- `grep`: `ggrep (GNU grep) 3.12`
- `bats`: `Bats 1.14.0`
- `bash`: `GNU bash, version 5.3.20(1)-release (aarch64-apple-darwin27.0.0)`
- `python3`: `Python 3.14.7`

## Decision Table Verification

| Test name | Input `.number` | Expected output | Match |
| --- | --- | --- | --- |
| `0 eggs` | `0` | `0` | ✓ |
| `1 egg` | `16` | `1` | ✓ |
| `4 eggs` | `89` | `4` | ✓ |

## Cases

- **a_real_reference**: PASS (exit `0`, hashes identical)
- **b_zero_test**: PASS (exit `1`, hashes identical)
- **c_failing_reference**: PASS (exit `1`, hashes identical)
- **d_child_nonzero**: PASS (exit `2`, hashes identical)
- **e_wrong_table_row**: PASS (exit `N/A`, hashes identical)

## Real run: 4/4 passed, 0 failed
