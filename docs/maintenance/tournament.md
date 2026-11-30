# Tournament test-generation reproducibility

The tournament Bats tests are generated from three maintained inputs:

- `exercises/practice/tournament/.meta/tests.toml` selects canonical test UUIDs and controls inclusion/reimplementation.
- `exercises/practice/tournament/.meta/template.j2` defines the Bats test rendering.
- `bin/test-generator` loads the canonical Exercism problem specifications and writes `test-tournament.bats`.

Do not hand-edit the generated Bats file. Change the metadata or template, then regenerate it.

## Prerequisites

- Python 3.11 or newer (the generator uses `tomllib`).
- The generator's Python dependency, Jinja2.
- The repository's normal exercise-validation dependencies: jq 1.8, Bats, Bash 4 or newer, and GNU grep.
- A local Exercism `problem-specifications` checkout containing
  `exercises/tournament/canonical-data.json` at:

  ```text
  ${XDG_CACHE_HOME:-~/.cache}/exercism/configlet/problem-specifications
  ```

  Create or update that checkout with `./bin/fetch-configlet && ./bin/configlet sync` from the repository root before running the checker. The checker never silently skips when canonical data is absent.

## Reproduce and validate

From the repository root:

```sh
python3 bin/test-generator --no-pull tournament
python3 work/R07-T042/check.py
```

The checker creates isolated temporary working copies and uses one frozen copy of the canonical specifications for each run. On success it writes `work/R07-T042/evidence/report.json` with the input paths, named-case inputs and expected outcomes, canonical/generated SHA-256 digests, actual validator test count/output, and tool versions. It runs the generator twice from clean copies, verifies that both runs used the same SHA-256 digest of `canonical-data.json`, compares the two generated Bats outputs after removing only the single generated timestamp header, and confirms the committed `test-tournament.bats` is up to date. It then runs the generated Bats suite directly against the tournament exemplar as the reference solution, requiring a non-zero TAP test plan and a passing exit status. Running Bats directly also avoids relying on Bash 4-only features in the general validation wrapper on macOS.

Exit status:

- `0`: generation is reproducible and reference validation passed.
- `1`: generation, comparison, or validation failed; the diagnostic is printed.
- `2`: canonical problem specifications are missing; install/update them and rerun.

A missing cache is a prerequisite failure, not a passing reproducibility result. The checker does not download specifications or modify the user's cache.
