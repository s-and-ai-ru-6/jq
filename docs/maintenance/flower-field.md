# Maintenance Runner: `flower-field`

This document describes the isolated test runner for `exercises/practice/flower-field` in [`tools/course_checks/r07-t059.py`](../../tools/course_checks/r07-t059.py).

## Run Command

```sh
python3 tools/course_checks/r07-t059.py
```

Optional flags:

- `--json`: emit a machine-readable JSON summary with `plan`, `executed`, `passed`, `failed`, `skipped`, and `hashes_unchanged`.
- `--reference <path>`: test an alternative `.jq` implementation inside the temporary copy only.
- `--empty-tests`: replace the temporary copy's `.bats` file with an empty suite to verify zero-test failure handling.
- `--validate-script <path>`: override `bin/validate_one_exercise` inside the temporary root (used for failure-propagation and signal-handling checks).

## Tool Requirements

Verified on:

- `git version 2.54.0`
- `jq-1.8.2` (track target: `jq 1.8`)
- `ggrep (GNU grep) 3.12` (required for `-P` PCRE matching in `bin/validate_one_exercise`)
- `Bats 1.14.0`
- `GNU bash, version 5.3.20(1)-release`
- `Python 3.14.7`

## How the Runner Locates Reference and Tests

1. `tools/course_checks/r07-t059.py` parses [`exercises/practice/flower-field/.meta/config.json`](../../exercises/practice/flower-field/.meta/config.json) as JSON and reads:
   - `files.solution[0]`: `flower-field.jq` (unsolved learner stub)
   - `files.test[0]`: `test-flower-field.bats` (12 `@test` cases; `no rows` is excluded in `.meta/tests.toml`)
   - `files.example[0]`: `.meta/example.jq` (maintained reference implementation)
   - `files.invalidator`: `bats-extra.bash`, `bats-jq.bash`
2. It rejects missing files, absolute paths, `..` traversal, symlinks, and paths resolving outside `exercises/practice/flower-field`.
3. It copies `exercises/practice/flower-field` (including `.meta/` and `.docs/` dotfiles) and `bin/validate_one_exercise` into a fresh temporary root (`tempfile.mkdtemp(prefix="r07-t059-runner-")`), substitutes `.meta/example.jq` (or `--reference`) into the temporary copy only, and executes `bin/validate_one_exercise exercises/practice/flower-field` from that temporary root.
4. `bin/validate_one_exercise` runs `BATS_RUN_SKIPPED=true bats test-flower-field.bats`, enabling all 12 tests and printing TAP output (`1..12`, `ok 1`..`ok 12`).

## Exit Statuses

- `0`: `bin/validate_one_exercise` exited `0`, TAP plan header was readable, `executed > 0`, `failed == 0`, `skipped == 0`, and all SHA-256 hashes of `exercises/practice/flower-field` matched before and after the run.
- Non-zero: configuration/path error (`1`), zero-test run or unreadable TAP output (`1`), test failure or skipped test (`1` or child exit code), child non-zero exit code propagated directly, SHA-256 hash mismatch (`1`), or `128 + signum` on `SIGINT`/`SIGTERM`.

## Isolation, Cleanup, and Limitations

- **Learner file protection:** Every file in `exercises/practice/flower-field` is SHA-256 hashed before the run and re-hashed in a `finally` block after cleanup; any change fails the run.
- **Signal handling:** On `SIGINT` or `SIGTERM`, the runner terminates the child process group (`os.killpg`), removes the temporary directory, verifies the original exercise hashes, and exits non-zero.
- **Limitation:** `SIGKILL` (`kill -9`) cannot be caught or handled by any process, so a `SIGKILL` sent directly to `r07-t059.py` will bypass the `finally` cleanup block and leave its temporary directory behind (the original `exercises/practice/flower-field` files remain untouched because all substitutions happen in the temporary copy).
