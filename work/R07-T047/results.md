# R07-T047 local evidence

- jq: jq-1.7.1-apple
- Python: 3.14.7
- Full reference validation was blocked before Bats by macOS Bash 3.2: `readarray: command not found`.

Input: `{"legacy":{"1":["A","E"],"3":["B"]}}`

| check | expected | actual |
| --- | --- | --- |
| Constructed mapping | `{"a":1,"b":3,"e":1}` | `{"a":1,"b":3,"e":1}` |
| Stream contrast | `["a","e","b"]` | `["a","e","b"]` |
