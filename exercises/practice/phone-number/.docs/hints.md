# Hints

## General

- Normalizing phone numbers typically requires two phases: cleaning/formatting normalization, followed by structure and validity assertions.
- When validating input constraints that require error halting, jq provides `halt_error` (e.g., `"error message" | halt_error`), which writes the message to standard error and halts execution with a non-zero exit code.

## Approach Selection: Chained Assertion Pipeline vs. Structured Index Slicing

When solving `phone-number` in jq, there are two primary approaches for data representation and validation:

### 1. Chained Assertion Pipeline (Reference Technique)
- **Data Representation**: Treats the sanitized phone number as a fluid string passing through a linear pipeline of self-contained assertion and refutation filters (`assert(cond; err)` and `refute(cond; err)`).
- **Control Flow**: Linear composition:
  ```jq
  .phrase
  | gsub("[() +.-]"; "")
  | assert(...)
  | refute(test("^...0"); "exchange code cannot start with zero")
  ```
- **Trade-offs**: Very modular and declarative because each validation requirement is isolated as its own filter step. However, verifying positional constraints like exchange codes relies on regular expression matching (`test("^...0")`), which invokes the regex engine multiple times.

### 2. Structured Branching with Index Slicing
- **Data Representation**: Normalizes the length and optional country code first, then accesses positional digits directly via string slicing (`.[0:1]` for the area code, `.[3:4]` for the exchange code).
- **Control Flow**: Conditional branching (`if ... elif ... else`):
  ```jq
  .phrase
  | gsub("[() +.-]"; "")
  | if length == 11 and startswith("1") then .[1:] else . end
  | if .[0:1] == "0" then fail(...)
    elif .[3:4] == "0" then fail(...)
    ...
  ```
- **Trade-offs**: Inspecting digits by slice index (`.[3:4]`) is $O(1)$ and avoids multiple regex passes. The trade-off is more coupled branching logic compared to the linear assertion pipeline.

### Worked Example: `"+1 (223) 456-7890"`
1. **Cleaning**: Stripping `[ ()+.-]` produces `"12234567890"`.
2. **Length & Prefix**: Length is 11, starts with `"1"`, so strip prefix `"1"`, leaving `"2234567890"` (length 10).
3. **Field Validation**:
   - Area code: `.[0:1]` is `"2"` (valid: not `"0"` or `"1"`).
   - Exchange code: `.[3:4]` is `"4"` (valid: not `"0"` or `"1"`).
4. **Result**: Output `"2234567890"`.
