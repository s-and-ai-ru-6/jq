# Maintaining diamond

## Isolated reference check

Run this from the repository root:

```sh
python3 tools/course_checks/r07-t029.py diamond --repo-root .
```

The runner reads the solution, test, and example paths from `exercises/practice/diamond/.meta/config.json`, copies the entire exercise (including dotfiles) to a temporary directory, substitutes the example only for the copied learner stub, and calls `bin/validate_one_exercise` on that copy. It reports the TAP plan count, rejects a zero-test selection and a failed child, and compares SHA-256 hashes of the learner stub, tests, and reference before and after execution. Temporary files are removed even if validation fails.

The suite covers the single-row `A` case, the `B` diamond without a row containing three groups of spaces, the smallest non-degenerate odd-side diamond (`C`), and the remaining enabled cases.
