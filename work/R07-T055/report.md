# R07-T055: Cost Analysis of `rna-transcription` Reference Implementation

## Reference Implementation

`exercises/practice/rna-transcription/.meta/example.jq`:

```jq
def toRna:  split("") |
            map({"G":"C", "C":"G", "A":"U", "T":"A"}[.]) |
            join("");
```

## Validation Summary

- Command (executed in isolated temporary copy): `bin/validate_one_exercise exercises/practice/rna-transcription`
- Child exit code: `0`
- Executed cases: `6` / `6` planned
- Named cases verified: `Empty RNA sequence`, `RNA complement of cytosine is guanine`, `RNA complement of guanine is cytosine`
- Learner stub (`exercises/practice/rna-transcription/rna-transcription.jq`): unsolved confirmed (`returncode=1`, `0/6` passed)

| # | Test Case | Status |
|---|---|---|
| 1 | Empty RNA sequence | `ok` |
| 2 | RNA complement of cytosine is guanine | `ok` |
| 3 | RNA complement of guanine is cytosine | `ok` |
| 4 | RNA complement of thymine is adenine | `ok` |
| 5 | RNA complement of adenine is uracil | `ok` |
| 6 | RNA complement | `ok` |

## Cost Model & Measurement

Input size $n$ is the number of DNA nucleotide symbols (`A`, `C`, `G`, `T`) in `.dna`.

Each `jq` subprocess invocation incurs two distinct cost components:

1. **Process startup & filter compilation ($O(1)$ per invocation)**: OS process spawn, `jq` runtime initialization, parsing/compiling `include "./rna-transcription"; .dna | toRna`, and parsing an empty JSON wrapper. Measured at $n = 0$ (`{"dna": ""}`), this fixed floor has a median of **2.862 ms**.
2. **Algorithm work + JSON string I/O ($\Theta(n)$ work in `toRna`)**:
   - `split("")`: splits the $n$-character DNA string into an array of $n$ single-character strings ($\Theta(n)$ time and $\Theta(n)$ intermediate array space).
   - `map({"G":"C", "C":"G", "A":"U", "T":"A"}[.])`: iterates over all $n$ symbols, performing an $O(1)$ 4-key object lookup per symbol ($\Theta(n)$ time and $\Theta(n)$ output array space).
   - `join("")`: concatenates the $n$ mapped RNA characters into the output string ($\Theta(n)$ time and $\Theta(n)$ output string space).

All measured inputs were constructed from valid DNA nucleotides (`ACGT` cycle) and verified for exact output equality against the specification before timing. Each size was run for 7 repetitions in a constant environment.

| Input Size ($n$ symbols) | Role | Repetitions | Median Wall Time (ms) | Net Above $n=0$ Baseline (ms) | Min–Max (ms) | Correctness |
|---|---|---:|---:|---:|---:|---|
| 0 | startup_and_compile_baseline | 7 | 2.862 | 0.000 | 2.645–3.005 | `True` |
| 1000 | measured_domain_size | 7 | 3.501 | 0.639 | 3.332–3.657 | `True` |
| 10000 | measured_domain_size | 7 | 10.561 | 7.699 | 10.348–10.677 | `True` |
| 50000 | measured_domain_size | 7 | 51.025 | 48.163 | 50.740–51.601 | `True` |

## Tool Versions

- `jq`: `jq-1.8.2`
- `bats`: `Bats 1.14.0`
- `bash`: `GNU bash, version 5.3.20(1)-release (aarch64-apple-darwin27.0.0)`
- `python3`: `Python 3.9.6`
- `git HEAD`: `9b918b80c54b40561fbd535446bad298848adfeb`
