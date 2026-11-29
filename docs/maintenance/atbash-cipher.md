# Maintaining atbash-cipher tests

## Source and generated files

The maintained test inputs and enablement are in `exercises/practice/atbash-cipher/.meta/tests.toml`. Each UUID selects a canonical case from the shared Exercism problem-specifications cache. The Jinja template at `.meta/template.j2` and the test generator at `bin/test-generator` render the Bats file declared by `.meta/config.json`: `test-atbash-cipher.bats`. The config also declares the learner stub `atbash-cipher.jq` and reference `.meta/example.jq`.

The Bats file is generated. Do not edit it by hand. The generator writes a timestamp, so compare generated files after replacing only the `# generated on ...` line.

## Reproduce and verify

The generator's entry point is:

```sh
python3 bin/test-generator --no-pull atbash-cipher
```

It expects the problem-specifications checkout in the Configlet cache and Jinja2 installed. From the repository root, create the cache with the track's setup flow if needed, then run the focused, no-pull command. The reusable check runs that entry point in two fresh exercise copies and compares the outputs:

```sh
python3 tools/course_checks/r07-t032.py --repo-root .
python3 work/R07-T032/check.py
```

| Case from `.meta/tests.toml` | Input phrase | Expected encoded output |
| --- | --- | --- |
| `encode:encode yes` | `yes` | `bvh` |
| `encode:encode no` | `no` | `ml` |
| `encode:encode OMG` | `OMG` | `lnt` |

These descriptions are retained in the generated Bats test names. The round-trip check also confirms the enabled case set remains unchanged across both generations.
