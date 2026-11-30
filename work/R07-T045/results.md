# R07-T045 local evidence

- jq: jq-1.7.1-apple
- Python: 3.14.7
- Full `bin/validate_one_exercise` was blocked before Bats by this macOS Bash 3.2 shell: `readarray: command not found`. The required Bats validation remains unverified.

## Reference outputs

| number | operation | expected | actual |
| ---: | --- | ---: | ---: |
| 1 | squareOfSum | 1 | 1 |
| 1 | sumOfSquares | 1 | 1 |
| 1 | difference | 0 | 0 |
| 5 | squareOfSum | 225 | 225 |
| 5 | sumOfSquares | 55 | 55 |
| 5 | difference | 170 | 170 |
| 100 | squareOfSum | 25502500 | 25502500 |
| 100 | sumOfSquares | 338350 | 338350 |
| 100 | difference | 25164150 | 25164150 |

## CLI wall-clock observations

Five repetitions for each input; correctness was asserted before collecting each sample. Times include jq process startup and JSON parsing. These measurements use the available jq 1.7.1 and do not isolate algorithm time.

| number | samples (ms) | median (ms) |
| ---: | --- | ---: |
| 1 | 2.216, 2.245, 2.311, 2.085, 2.239 | 2.239 |
| 5 | 2.070, 2.938, 2.973, 2.393, 2.828 | 2.828 |
| 100 | 2.732, 2.373, 2.263, 2.244, 2.163 | 2.263 |
