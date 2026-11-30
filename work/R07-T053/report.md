# R07-T053 Evidence Report (`protein-translation`)

## Summary

- Exercise: `protein-translation`
- Executed Bats cases (original reference): **31**
- Mutant description: `if . == "STOP" then break $translate` -> `if . == "STOP" then empty`
- Minimal rejecting test: `Translation stops if STOP codon at beginning of sequence` (`e30e8505-97ec-4e5f-a73e-5726a1faa1f4`)
- Mutant validator exit code: `1` (non-zero as expected)
- Learner stub unsolved in working tree: `True`
- Working tree hashes unchanged before/after: `True`

## Original vs. Mutant Comparison

| Case | Input | Expected | Original | Mutant |
| --- | --- | --- | --- | --- |
| `Empty RNA sequence results in no proteins` | `{"strand": ""}` | `[]` | `[]` | `[]` |
| `Methionine RNA sequence` | `{"strand": "AUG"}` | `["Methionine"]` | `["Methionine"]` | `["Methionine"]` |
| `Phenylalanine RNA sequence 1` | `{"strand": "UUU"}` | `["Phenylalanine"]` | `["Phenylalanine"]` | `["Phenylalanine"]` |
| `Translation stops if STOP codon at beginning of sequence` | `{"strand": "UAGUGG"}` | `[]` | `[]` | `["Tryptophan"]` |

## Tool Versions

- `python3`: `Python 3.9.6`
- `jq`: `jq-1.8.2`
- `bats`: `Bats 1.14.0`
- `bash`: `GNU bash, version 5.3.20(1)-release (aarch64-apple-darwin27.0.0)`
- `git`: `git version 2.56.1`
- `gnu_grep`: `ggrep (GNU grep) 3.12`
- `configlet`: `4.0.3`

## Original Validator Output

```text
Processing protein-translation
1..31
ok 1 Empty RNA sequence results in no proteins
ok 2 Methionine RNA sequence
ok 3 Phenylalanine RNA sequence 1
ok 4 Phenylalanine RNA sequence 2
ok 5 Leucine RNA sequence 1
ok 6 Leucine RNA sequence 2
ok 7 Serine RNA sequence 1
ok 8 Serine RNA sequence 2
ok 9 Serine RNA sequence 3
ok 10 Serine RNA sequence 4
ok 11 Tyrosine RNA sequence 1
ok 12 Tyrosine RNA sequence 2
ok 13 Cysteine RNA sequence 1
ok 14 Cysteine RNA sequence 2
ok 15 Tryptophan RNA sequence
ok 16 STOP codon RNA sequence 1
ok 17 STOP codon RNA sequence 2
ok 18 STOP codon RNA sequence 3
ok 19 Sequence of two protein codons translates into proteins
ok 20 Sequence of two different protein codons translates into proteins
ok 21 Translate RNA strand into correct protein list
ok 22 Translation stops if STOP codon at beginning of sequence
ok 23 Translation stops if STOP codon at end of two-codon sequence
ok 24 Translation stops if STOP codon at end of three-codon sequence
ok 25 Translation stops if STOP codon in middle of three-codon sequence
ok 26 Translation stops if STOP codon in middle of six-codon sequence
ok 27 Sequence of two non-STOP codons does not translate to a STOP codon
ok 28 Non-existing codon can't translate
ok 29 Unknown amino acids, not part of a codon, can't translate
ok 30 Incomplete RNA sequence can't translate
ok 31 Incomplete RNA sequence can translate if valid until a STOP codon
```
