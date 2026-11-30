# Maintenance Map: `beer-song`

This document maps the maintained files for `exercises/practice/beer-song` and explains how the track validation runner locates and executes the exercise tests.

## File-Role Map

All file roles are declared in [`exercises/practice/beer-song/.meta/config.json`](../../exercises/practice/beer-song/.meta/config.json):

| Role | Config key | Path | Notes |
| --- | --- | --- | --- |
| Learner solution stub | `files.solution[0]` | `exercises/practice/beer-song/beer-song.jq` | Kept unsolved (`"Remove this line and implement your solution" \| halt_error`). |
| Reference implementation | `files.example[0]` | `exercises/practice/beer-song/.meta/example.jq` | Maintained reference solution used during validation. |
| Test suite (generated) | `files.test[0]` | `exercises/practice/beer-song/test-beer-song.bats` | Generated Bats suite (`# generated on 2022-11-02T20:58:59Z`) containing 8 `@test` cases. Do not hand-edit. |
| Test helpers | `files.invalidator` | `exercises/practice/beer-song/bats-extra.bash`, `exercises/practice/beer-song/bats-jq.bash` | Shared Bats assertions and `jq` test helper loaded by `test-beer-song.bats`. |
| Canonical test selection | — | `exercises/practice/beer-song/.meta/tests.toml` | Auto-generated via `configlet sync`; maps canonical UUIDs to test descriptions. |
| Exercise instructions | — | `exercises/practice/beer-song/.docs/instructions.md` | Problem statement and expected lyrics. |

## How the Runner Locates Files and Enables Skipped Tests

1. `bin/validate_one_exercise` changes into the exercise directory (`exercises/practice/beer-song`) and reads `./.meta/config.json` with `jq`:
   - `stub` from `.files.solution[0]` (`beer-song.jq`)
   - `tests` from `.files.test[0]` (`test-beer-song.bats`)
   - `solution` from `.files.example[0] // .files.exemplar[0]` (`.meta/example.jq`)
   - `editor_files` from `.files.editor[]?` (empty for `beer-song`)
2. For practice exercises other than `hello-world`, `bin/validate_one_exercise` uses GNU `grep` (`ggrep` or `grep -cP`) to verify there is exactly one commented skip directive (`#[[ $BATS_RUN_SKIPPED == "true" ]] || skip`) in `test-beer-song.bats`.
3. It creates a temporary directory (`mktemp -d`), copies `.meta/example.jq` to `<tmpdir>/beer-song.jq`, copies `test-beer-song.bats` and `bats-*.bash` into `<tmpdir>`, and leaves the learner stub in the working tree untouched.
4. It runs `BATS_RUN_SKIPPED=true bats "test-beer-song.bats"` inside `<tmpdir>`. Setting `BATS_RUN_SKIPPED=true` causes `[[ $BATS_RUN_SKIPPED == "true" ]] || skip` in tests 2–8 to succeed without calling `skip`, so all 8 tests execute.
5. `bats` prints the TAP plan header `1..8` followed by `ok 1` through `ok 8`, which reports the executed test count.

## Reproducible Validation Commands

Validate the metadata path resolution:

```sh
python3 tools/course_checks/r07-t058.py exercises/practice/beer-song
```

Run the exercise test suite against `.meta/example.jq` in an isolated temporary directory:

```sh
bin/validate_one_exercise exercises/practice/beer-song
```
