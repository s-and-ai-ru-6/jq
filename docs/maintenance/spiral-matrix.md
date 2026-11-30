# Maintaining spiral-matrix tests

## File roles (generated vs. hand-maintained)

The role map in `exercises/practice/spiral-matrix/.meta/config.json` declares:

- `solution`: `spiral-matrix.jq` — **hand-maintained** learner starter stub (`"Remove this line and implement your solution" | halt_error`); must stay unsolved in git.
- `example`: `.meta/example.jq` — **hand-maintained** reference implementation validated in isolation by `bin/validate_one_exercise`.
- `test`: `test-spiral-matrix.bats` — **generated** Bats test suite produced by `bin/test-generator` (do not edit by hand).
- `invalidator`: `bats-extra.bash`, `bats-jq.bash` — track-maintained Bats/jq helper libraries copied from `lib/`.

Other exercise files:

- `exercises/practice/spiral-matrix/.meta/tests.toml` — case selection/enablement synced with Exercism `problem-specifications` (maintainers set `include = false` or `comment` when excluding cases).
- `exercises/practice/spiral-matrix/.meta/template.j2` — **hand-maintained** Jinja2 template rendering `@test` blocks from canonical cases; uncomments the `[[ $BATS_RUN_SKIPPED == "true" ]] || skip` guard only for `loop.first`.
- `exercises/practice/spiral-matrix/.docs/instructions.md` — **generated/synced** exercise instructions (`.github/workflows/run-configlet-sync.yml` runs `configlet-sync.yml` with `sync_docs: true`, `sync_tests: false`).

## Route from `tests.toml` to `test-spiral-matrix.bats`

`bin/test-generator` reads:

1. `exercises/practice/spiral-matrix/.meta/tests.toml` (enabled case UUIDs; all 6 cases are enabled)
2. `$XDG_CACHE_HOME/exercism/configlet/problem-specifications/exercises/spiral-matrix/canonical-data.json` (defaults to `~/.cache/exercism/configlet/problem-specifications/exercises/spiral-matrix/canonical-data.json`)
3. `exercises/practice/spiral-matrix/.meta/template.j2`
4. `exercises/practice/spiral-matrix/.meta/config.json` (resolves `files.solution[0]` and `files.test[0]`)

and writes `exercises/practice/spiral-matrix/test-spiral-matrix.bats`.

### Anchor cases (and remaining enabled cases)

| Case (`@test` / `.meta/tests.toml`) | UUID in `.meta/tests.toml` | Canonical input (`canonical-data.json`) | Expected output in `test-spiral-matrix.bats` |
| --- | --- | --- | --- |
| `empty spiral` | `8f584201-b446-4bc9-b132-811c8edd9040` | `{"size": 0}` | `[]` |
| `trivial spiral` | `e40ae5f3-e2c9-4639-8116-8a119d632ab2` | `{"size": 1}` | `[[1]]` |
| `spiral of size 2` | `cf05e42d-eb78-4098-a36e-cdaf0991bc48` | `{"size": 2}` | `[[1, 2], [4, 3]]` |
| `spiral of size 3` | `1c475667-c896-4c23-82e2-e033929de939` | `{"size": 3}` | `[[1, 2, 3], [8, 9, 4], [7, 6, 5]]` |
| `spiral of size 4` | `05ccbc48-d891-44f5-9137-f4ce462a759d` | `{"size": 4}` | `[[1, 2, 3, 4], [12, 13, 14, 5], [11, 16, 15, 6], [10, 9, 8, 7]]` |
| `spiral of size 5` | `f4d2165b-1738-4e0c-bed0-c459045ae50d` | `{"size": 5}` | `[[1, 2, 3, 4, 5], [16, 17, 18, 19, 6], [15, 24, 25, 20, 7], [14, 23, 22, 21, 8], [13, 12, 11, 10, 9]]` |

## Reproduce and verify

Prerequisites: Python 3.11+ (`tomllib` + `jinja2`), `problem-specifications` in `$XDG_CACHE_HOME/exercism/configlet/problem-specifications` (or `~/.cache/exercism/configlet/problem-specifications`), `jq` (track CI uses 1.8), GNU `grep` (`ggrep` on macOS), `bats`, and Bash 4+.

Regenerate the Bats test file offline without mutating the specs cache (`--no-pull` skips `git pull` inside `problem-specifications`):

```sh
python3 bin/test-generator --no-pull exercises/practice/spiral-matrix
```

The generator injects a UTC ISO-8601 header comment (`# generated on <timestamp>`). When comparing two generated outputs or comparing against the checked-in `test-spiral-matrix.bats`, normalize only that `# generated on ...` header line; all remaining lines must match byte-for-byte.

Run the reusable focused regeneration check and the assignment validation check:

```sh
python3 tools/course_checks/r07-t052.py --repo-root .
python3 work/R07-T052/check.py
```

Run the track validator directly on the exercise (substitutes `.meta/example.jq` only inside a temporary `mktemp -d` directory):

```sh
bin/validate_one_exercise exercises/practice/spiral-matrix
```
