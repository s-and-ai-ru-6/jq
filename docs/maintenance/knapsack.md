# Knapsack isolated reference check

Run `python3 tools/course_checks/r07-t049.py` from the repository root. The
runner reads the `solution`, `test`, and `example` roles from
`exercises/practice/knapsack/.meta/config.json`, copies the full exercise
(including hidden files) into a temporary directory, substitutes the
maintained example for the learner file in that copy, and invokes
`bin/validate_one_exercise`. It rejects a failed child process, a missing or
zero Bats count, and removes its temporary directory when it exits.

The command prints the executed case count and checks that the learner file's
SHA-256 is unchanged. `work/R07-T049/check.py` also exercises success,
deliberately failing-reference, and zero-test cases, hashing the learner file
before and after each run. The learner stub remains unsolved.

Requirements: jq 1.8, GNU grep, Bats, bash and Python 3. The runner checks
the same local toolchain used by `bin/validate_one_exercise`.
