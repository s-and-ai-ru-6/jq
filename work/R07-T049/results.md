# R07-T049 local evidence

- jq: jq-1.7.1-apple
- Python: 3.14.7
- Full validator was blocked before Bats by macOS Bash 3.2: `readarray: command not found`. This prevented the success, failing-reference, and zero-test Bats probes from completing.

| case | expected | reference output |
| --- | ---: | ---: |
| no items | 0 | 0 |
| one item, too heavy | 0 | 0 |
| five items (cannot be greedy by weight) | 21 | 21 |

- Learner stub SHA-256 before/after direct reference checks: `f8200a1bca5047e466c2d01aafa48aae819243453000300dfaad5d7d9d2f0b82` / `f8200a1bca5047e466c2d01aafa48aae819243453000300dfaad5d7d9d2f0b82` (identical).
