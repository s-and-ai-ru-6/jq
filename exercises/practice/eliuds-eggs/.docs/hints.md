# Hints

## jq input format

The exercise gives you a JSON object with a single field:

```json
{ "number": 89 }
```

Your filter receives that object as `.` and must output a plain integer — the count of `1` bits in the binary representation of `.number`.

---

## Contract cases: input/output walkthrough

The test suite includes four cases. The three named ones below are highlighted because they illustrate the most important boundary conditions.

### Decision table

| Test name | Input `.number` | Binary representation | `1`-bits | Required output | Specification basis |
| --- | --- | --- | --- | --- | --- |
| `0 eggs` | `0` | `0` | 0 | `0` | Zero has no `1` bits; counting `1` bits in zero must return `0`. |
| `1 egg` | `16` | `10000` | 1 | `1` | 16 = 2⁴. Its binary has exactly one `1` bit. |
| `4 eggs` | `89` | `1011001` | 4 | `4` | 89 = 64+16+8+1; bits 6,4,3,0 are set — four `1` bits. See Introduction Example 1. |
| `13 eggs` | `2000000000` | `1110111000111101101001000000000` | 13 | `13` | Decimal 2 000 000 000 written in binary has 13 `1`-bits. |

### Why `0 eggs` → `0`

The specification says count the number of `1` bits in the binary representation of the number.
The number `0` in binary is `0` — there are no `1` bits.
Therefore the result is `0`.

### Why `1 egg` → `1`

`16` in binary is `10000`.
There is exactly one `1` bit at position 4 (zero-indexed from the right).
Therefore the result is `1`.

### Why `4 eggs` → `4`

`89` in binary is `1011001`:

```
bit position:  6  5  4  3  2  1  0
bit value:     1  0  1  1  0  0  1
```

Bits 6, 4, 3 and 0 are `1`. That is 4 bits set.
Therefore the result is `4`.
This is also the worked example in the Introduction (`89` eggs displayed → 4 actual eggs).

---

## Inputs outside the exercise contract

The exercise specification defines the input as a non-negative integer (`number ≥ 0`).
Inputs that fall outside this contract — such as negative numbers, non-integers, non-numeric values, or objects missing the `number` field — have **unspecified behaviour**.

> **Observed (not required):** When given a negative integer, the reference implementation
> enters a tail-recursive loop that never terminates because repeated floor-division of a
> negative number does not approach zero. No exception or error is specified for this case.
> Do not add an exception rule or input coercion for it; the specification does not require one.

---

## Reproducible validation command

Run all four tests against the reference implementation in an isolated temporary directory:

```sh
python3 work/R07-T060/check.py
```

Or directly with the track validator:

```sh
bin/validate_one_exercise exercises/practice/eliuds-eggs
```

(The validator copies `.meta/example.jq` over `pop-count.jq` in a temporary directory
and runs `BATS_RUN_SKIPPED=true bats test-pop-count.bats`.)
