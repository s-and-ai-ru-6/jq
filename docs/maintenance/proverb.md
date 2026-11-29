# Maintaining proverb

## File roles

The exercise declares its file roles in `exercises/practice/proverb/.meta/config.json`:

| Role | Declared path | Purpose |
| --- | --- | --- |
| Learner solution | `exercises/practice/proverb/proverb.jq` | Unsolved starter edited by learners |
| Reference example | `exercises/practice/proverb/.meta/example.jq` | Maintained implementation used for validation |
| Bats tests | `exercises/practice/proverb/test-proverb.bats` | Generated test suite consumed by the runner |
| Editor helpers | `exercises/practice/proverb/bats-extra.bash`, `bats-jq.bash` | Shared Bats assertions and jq helpers |

The test cases are maintained canonically in `exercises/practice/proverb/.meta/tests.toml`; the Bats file is generated from that metadata and the exercise template. Do not edit generated Bats cases by hand. The runner reads the declared test path from `config.json`, copies it with the helper files, and runs it against the declared solution path. In an isolated check, the reference example is copied over the learner stub only in a temporary directory.

## Reproduce the focused check

From the repository root, run:

```sh
python3 tools/course_checks/r07-t028.py \
  --config exercises/practice/proverb/.meta/config.json \
  --exercise-root exercises/practice/proverb
python3 work/R07-T028/check.py
```

The first command verifies every declared role path stays inside the exercise and exists. The coursework check also exercises the checker with missing example, missing test, and parent-traversal fixtures, then validates the reference against the enabled Bats suite. The maintained examples include zero pieces, one piece, and two pieces.
