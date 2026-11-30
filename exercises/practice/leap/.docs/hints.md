# Hints

## General

- A leap year occurs on every year that is evenly divisible by 4, except every year that is evenly divisible by 100, unless the year is also evenly divisible by 400.
- In jq, the modulo remainder operator is `%` (e.g. `2024 % 4 == 0`).
- Boolean operator precedence: `and` has higher binding precedence than `or` in jq expressions.

## Language Specific: Default Values with Alternative Operator (`//`) and Falsiness

In jq, expressions can produce `null` when indexing a key that does not exist in an object. To guard against missing fields and supply a fallback value, jq provides the alternative operator `//`:

```text
p // q
```

The expression `p // q` yields the values of `p` unless `p` produces `false` or `null`, in which case it yields `q`.

### Executable Micro-Examples

1. **Extracting a field when present:**
   ```bash
   jq -nc '{"year": 2024} | (.year // 0)'
   ```
   **Output:**
   ```json
   2024
   ```

2. **Supplying a default when key is missing (`null`):**
   ```bash
   jq -nc '{} | (.year // 0)'
   ```
   **Output:**
   ```json
   0
   ```

### Exercise-Relevant Pitfall: `null` versus `false` Truthiness

In jq, **only `false` and `null` are considered false**; everything else (including `0`, `""`, `[]`, and `{}`) is considered true.

Because `//` checks for both `false` and `null`:
```bash
jq -nc 'false // 42'
# Output: 42 (fallback triggered because input is boolean false)
```
In contrast, `0` is truthy in jq:
```bash
jq -nc '0 // 42'
# Output: 0 (fallback NOT triggered because 0 is not null or false)
```

When validating year properties, accessing `.year` on `{}` returns `null`, causing `(.year // 0)` to safely yield `0` and prevent arithmetic errors with `null`.

For further details on conditionals and operators, consult the [jq Language Reference: Conditionals and Comparisons](https://jqlang.github.io/jq/manual/#conditionals-and-comparisons).
