# R07-T048 local evidence

- jq: jq-1.7.1-apple
- Python: 3.14.7
- Real `config.json`: PASS; five declared paths resolve inside the exercise.
- Invalid fixture checks: missing reference, missing test, and parent-traversal path were all rejected for the intended reason.
- Full reference validation was blocked before Bats by macOS Bash 3.2: `readarray: command not found`.

| number | expected | actual |
| ---: | --- | --- |
| 1 | I | I |
| 2 | II | II |
| 3 | III | III |
