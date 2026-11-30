# Maintaining protein-translation tests and contract

## Mutation-driven regression check

To verify that the `protein-translation` test suite catches a control-flow bug in STOP-codon handling, a deliberate mutant of `exercises/practice/protein-translation/.meta/example.jq` is tested in an isolated temporary copy:

- **Original behavior** (`.meta/example.jq`): `if . == "STOP" then break $translate` exits the `label $translate` scope as soon as a STOP codon is reached.
- **Mutant**: Replace `break $translate` with `empty` (`if . == "STOP" then empty`), which omits `"STOP"` from the output array but continues translating subsequent codons.

## Rejecting test and minimal input

- **Anchor cases unaffected by the mutant:**
  - `Empty RNA sequence results in no proteins` (`{"strand": ""}` → `[]`)
  - `Methionine RNA sequence` (`{"strand": "AUG"}` → `["Methionine"]`)
  - `Phenylalanine RNA sequence 1` (`{"strand": "UUU"}` → `["Phenylalanine"]`)
- **Minimal existing rejecting test:**
  - Test description: `Translation stops if STOP codon at beginning of sequence`
  - UUID in `.meta/tests.toml`: `e30e8505-97ec-4e5f-a73e-5726a1faa1f4`
  - Input: `{"strand": "UAGUGG"}` (6 nucleotides: one STOP codon + one coding codon)
  - Expected output (original): `[]`
  - Mutant output: `["Tryptophan"]` (rejected)

Other suite cases that also reject this mutant are `Translation stops if STOP codon in middle of three-codon sequence` (`4089bb5a-d5b4-4e71-b79e-b8d1f14a2911`), `Translation stops if STOP codon in middle of six-codon sequence` (`2c2a2a60-401f-4a80-b977-e0715b23b93d`), and `Incomplete RNA sequence can translate if valid until a STOP codon` (`43945cf7-9968-402d-ab9f-b8a28750b050`).

## Reproducing locally

Run the isolated check (does not modify the working tree or learner stub):

```sh
python3 work/R07-T053/check.py
```
