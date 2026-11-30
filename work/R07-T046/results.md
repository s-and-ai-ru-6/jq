# R07-T046 local evidence

- jq: jq-1.7.1-apple
- Python: 3.14.7
- Full reference validation was blocked before Bats by macOS Bash 3.2: `readarray: command not found`.

| word | expected | reference | direct-key alternative |
| --- | ---: | ---: | ---: |
| `a` | 1 | 1 | 1 |
| `A` | 1 | 1 | 1 |
| `z` | 10 | 10 | 10 |
| `cab` | 7 | 7 | 7 |
| `CAB` | 7 | 7 | 7 |
| `zoo` | 12 | 12 | 12 |
