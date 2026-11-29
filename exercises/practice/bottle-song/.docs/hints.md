# Hints

## General

- The input is a JSON object with `startBottles` and `takeDown`, and the output is a flat JSON array of strings with `""` between verses (never before the first or after the last verse).
- Handle singular vs. plural carefully: `1` uses `"bottle"`, while `0` (`"no"` / `"No"`) and `2`–`10` use `"bottles"`.

## Approach selection

Two common ways to structure `bottle-song` in `jq` differ in both **data representation** and **control flow**:

- **Range + positional array + flatten-and-slice**:
  - *Data representation*: Store capitalized words in a positional array (`["No", "One", ..., "Ten"]`) indexed by the integer count, and call `ascii_downcase` on the `"<word> green bottle(s)"` phrase for the fourth line.
  - *Control flow*: Stream counts with `range(.startBottles; .startBottles - .takeDown; -1)`, prepend `""` to each verse array, flatten once with `add`, and drop the leading `""` with `.[1:]`.
  - *Trade-off*: Concise and flattens in a single `add` pass without intermediate `+` array concatenations, at the cost of emitting a dummy leading `""` that must be sliced off and downcasing the full phrase on every verse.

- **Recursive verses + object dictionary**:
  - *Data representation*: Map stringified counts (`"0"`..`"10"`) to lowercase words in a JSON object, and capitalize only the first character for the first two lines.
  - *Control flow*: Recurse over `(current, remaining)` and branch on `remaining == 1` vs. `remaining > 1` so `""` is inserted only between verses.
  - *Trade-off*: Clearer when you want the verse-separator rule explicit in control flow with no dummy `""` or `.[1:]` slice; uses extra work and memory from recursive stack frames, repeated `+` array concatenations, `tostring` object lookups, and first-character slicing per verse.

## Worked example

Input (`startBottles = 2`, `takeDown = 1`):

```json
{
  "startBottles": 2,
  "takeDown": 1
}
```

Output (both approaches produce the same array; `2` uses plural `"bottles"` and `1` uses singular `"bottle"`):

```json
[
  "Two green bottles hanging on the wall,",
  "Two green bottles hanging on the wall,",
  "And if one green bottle should accidentally fall,",
  "There'll be one green bottle hanging on the wall."
]
```
