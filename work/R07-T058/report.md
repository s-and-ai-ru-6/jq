# R07-T058 Verification Report

## Tool Versions

- `git`: `git version 2.54.0 (Apple Git-157)`
- `jq`: `jq-1.8.2`
- `grep`: `ggrep (GNU grep) 3.12`
- `bats`: `Bats 1.14.0`
- `bash`: `GNU bash, version 5.3.20(1)-release (aarch64-apple-darwin27.0.0)`
- `python3`: `Python 3.14.7`

## Metadata Path Check

- Real config (`exercises/practice/beer-song/.meta/config.json`): **PASS** (exit `0`)
- Fixture `missing_reference`: **PASS** (failed as expected with exit `1`: `ERROR: files.example: declared file does not exist: '.meta/missing-example.jq'`)
- Fixture `missing_test`: **PASS** (failed as expected with exit `1`: `ERROR: files.test: declared file does not exist: 'missing-test.bats'`)
- Fixture `outside_exercise`: **PASS** (failed as expected with exit `1`: `ERROR: files.example: parent traversal ('..') is not allowed: '../outside.jq'`)

## Exercise Validation

- Command: `bin/validate_one_exercise` on isolated temp copy of `exercises/practice/beer-song`
- Exit code: `0`
- Executed tests: `8/8` passed, `0` failed
- Learner stub (`exercises/practice/beer-song/beer-song.jq`): unsolved (`"Remove this line and implement your solution" | halt_error`)

### Passed Cases

- `verse:single verse:first generic verse`
- `verse:single verse:last generic verse`
- `verse:single verse:verse with 2 bottles`
- `verse:single verse:verse with 1 bottle`
- `verse:single verse:verse with 0 bottles`
- `lyrics:multiple verses:first two verses`
- `lyrics:multiple verses:last three verses`
- `lyrics:multiple verses:all verses`
