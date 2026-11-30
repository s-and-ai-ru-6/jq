# Hints

## Input and output representation

Each test passes a JSON object with two keys to `jq -r -f yacht.jq`:

- `"dice"`: an array of five integers in `1..6` (the array may be unordered)
- `"category"`: a lowercase category name such as `"yacht"`, `"ones"`, `"full house"`, `"four of a kind"`, `"little straight"`, `"big straight"`, or `"choice"`

Your filter should output a single JSON number for the score.

## Decision table for key cases

| Test case | `"dice"` | `"category"` | Condition evaluated | Required score |
| --- | --- | --- | --- | --- |
| `Yacht` | `[5, 5, 5, 5, 5]` | `"yacht"` | All five dice show the same face (`5`) | `50` |
| `Not Yacht` | `[1, 3, 3, 2, 5]` | `"yacht"` | Dice do not all show the same face; failed category scores zero | `0` |
| `Ones` | `[1, 1, 1, 3, 5]` | `"ones"` | Three dice show `1` (`1 * 3 = 3`); order is ignored | `3` |

### Walkthrough

- **`Yacht`**: Every element of `[5, 5, 5, 5, 5]` is `5`, so the five-of-a-kind requirement for `"yacht"` holds and the score is `50`.
- **`Not Yacht`**: `[1, 3, 3, 2, 5]` contains four distinct faces. Because the dice do not satisfy `"yacht"`, the specification requires returning `0` rather than raising an error.
- **`Ones`**: Counting occurrences of `1` in `[1, 1, 1, 3, 5]` yields `3` (`1 * 3`). As shown by `Ones, out of order` (`[3, 1, 1, 5, 1]` -> `3`), `"dice"` is not assumed to be sorted.

## Ordering, errors, and unspecified inputs

- **No ordering assumption**: The specification states that the dice may be unordered. Do not require `"dice"` to be sorted in ascending or descending order.
- **No error cases**: Every test expects exit status `0` and a numeric score; unmet category rules score `0`.
- **Unspecified outside-contract inputs**: The exercise guarantees five dice with integer faces from `1` to `6` and a documented category string. Behavior for fewer or more than five dice, die values outside `1..6`, non-integer values, or unrecognized `"category"` strings is left unspecified by the exercise contract—do not add extra exception rules, type coercions, or ordering requirements beyond the specification.
