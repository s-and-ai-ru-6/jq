# Roman numerals exercise files

The canonical file roles are declared by the `files` object in
`exercises/practice/roman-numerals/.meta/config.json`:

| Role | Path | Purpose |
| --- | --- | --- |
| `solution` | `roman-numerals.jq` | Learner starter, kept unsolved |
| `example` | `.meta/example.jq` | Maintained reference copied into the isolated validation directory |
| `test` | `test-roman-numerals.bats` | Canonical Bats test source |
| `invalidator` | `bats-extra.bash`, `bats-jq.bash` | Test support files copied by the runner |

`bin/validate_one_exercise exercises/practice/roman-numerals` reads these
roles from config, copies the reference to the learner filename in a
temporary directory, copies the Bats file and support files, then runs Bats.
The runner does not overwrite the checked-in learner starter. The tests are
generated artifacts; update their canonical source rather than editing the
generated Bats file by hand.

Run `python3 tools/course_checks/r07-t048.py` from the repository root to
check every declared path and run the focused reference validation. The
coursework evidence and deliberate invalid-metadata fixtures are in
`work/R07-T048/`.
