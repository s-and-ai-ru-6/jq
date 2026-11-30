# Difference of Squares reference cost

The reference accepts a positive `number` and evaluates the requested
operation over `1..number`. For an input `n`, `seq` creates an array of `n`
numbers. `squareOfSum` then reduces that array once; `sumOfSquares` maps over
it once and reduces the result once. Each branch therefore performs O(n)
array work and stores O(n) values. The `range` and array materialization also
have O(n) work and space. This describes the jq operations, not total command
latency.

| `number` | Values visited by each linear pass |
| ---: | ---: |
| 1 | 1 |
| 5 | 5 |
| 100 | 100 |

`work/R07-T045/check.py` verifies the named reference outputs, runs at least
five timed CLI repetitions for each input, reports medians, and records the
jq and Python versions. Those wall-clock measurements include jq process
startup and JSON parsing; they do not isolate algorithm time, and the small
input sizes do not support a speedup claim. Use the check output as an
environment-specific observation, not a performance guarantee.

Run `python3 work/R07-T045/check.py` from the repository root. The focused
track validation requires jq 1.8, GNU grep, Bats, bash and Python 3.
