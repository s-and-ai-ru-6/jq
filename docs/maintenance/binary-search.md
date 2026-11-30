# Binary search maintenance

Run the focused isolation check from the repository root:

```sh
python3 work/R07-T039/check.py
```

The checker reads the maintained reference from `.meta/config.json`, copies the exercise (including dotfiles and bundled Bats helpers) into a temporary repository, substitutes the reference only in that copy, and invokes `bash bin/validate_one_exercise exercises/practice/binary-search` there. The child process runs with `BATS_RUN_SKIPPED=true` so every enabled case is exercised.

It runs every enabled test by setting `BATS_RUN_SKIPPED=true`, checks the TAP plan against the number of declared Bats tests, and requires the reference to pass. It also applies a deliberate one-line mutation to the reference and requires the suite to fail. A separate empty-suite case verifies that the assignment runner rejects a TAP plan of `1..0`; Bats itself can return success for an empty suite, so the non-zero-test guard is explicit.

The checker hashes learner solution files before and after each run and writes a machine-readable report under `work/R07-T039/evidence/`. Requirements: Python 3, jq 1.8, Bats, Bash 4 or newer, and GNU grep. The learner starter file is never overwritten, and all scratch directories are removed automatically.
