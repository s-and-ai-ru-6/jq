# R07-T050 Evidence Report (`yacht`)

## Summary

- Exercise: `yacht`
- Executed Bats cases via `bin/validate_one_exercise`: **29**
- Anchor cases verified: `Yacht`, `Not Yacht`, `Ones`
- Learner stub unsolved in working tree: `True`
- Working tree hashes unchanged before/after: `True`

## Anchor Case Decision Verification

| Case | Input | Expected | Actual | Status |
| --- | --- | ---: | ---: | --- |
| `Yacht` | `{"dice": [5, 5, 5, 5, 5], "category": "yacht"}` | `50` | `50` | PASS |
| `Not Yacht` | `{"dice": [1, 3, 3, 2, 5], "category": "yacht"}` | `0` | `0` | PASS |
| `Ones` | `{"dice": [1, 1, 1, 3, 5], "category": "ones"}` | `3` | `3` | PASS |

## All Executed Cases

All 29 cases in `test-yacht.bats` passed against `.meta/example.jq`.

## Tool Versions

- `python3`: `Python 3.9.6`
- `jq`: `jq-1.8.2`
- `bats`: `Bats 1.14.0`
- `bash`: `GNU bash, version 5.3.20(1)-release (aarch64-apple-darwin27.0.0)`
- `git`: `git version 2.56.1`
- `gnu_grep`: `ggrep (GNU grep) 3.12`
- `configlet`: `4.0.3`

## Validator Output

```text
Processing yacht
1..29
ok 1 Yacht
ok 2 Not Yacht
ok 3 Ones
ok 4 Ones, out of order
ok 5 No ones
ok 6 Twos
ok 7 Fours
ok 8 Yacht counted as threes
ok 9 Yacht of 3s counted as fives
ok 10 Fives
ok 11 Sixes
ok 12 Full house two small, three big
ok 13 Full house three small, two big
ok 14 Two pair is not a full house
ok 15 Four of a kind is not a full house
ok 16 Yacht is not a full house
ok 17 Four of a Kind
ok 18 Yacht can be scored as Four of a Kind
ok 19 Full house is not Four of a Kind
ok 20 Little Straight
ok 21 Little Straight as Big Straight
ok 22 Four in order but not a little straight
ok 23 No pairs but not a little straight
ok 24 Minimum is 1, maximum is 5, but not a little straight
ok 25 Big Straight
ok 26 Big Straight as little straight
ok 27 No pairs but not a big straight
ok 28 Choice
ok 29 Yacht as choice
```
