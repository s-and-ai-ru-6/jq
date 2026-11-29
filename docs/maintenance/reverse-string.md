# Maintaining reverse-string

The maintained reference is `exercises/practice/reverse-string/.meta/example.jq`; the learner stub is `exercises/practice/reverse-string/reverse-string.jq`. The generated Bats suite is `exercises/practice/reverse-string/test-reverse-string.bats`, with its case descriptions and enablement maintained in `.meta/tests.toml`.

## Mutation check

From the repository root:

```sh
python3 tools/course_checks/r07-t033.py --repo-root .
python3 work/R07-T033/check.py
```

The deliberate mutant leaves characters in forward order. The existing `a word` case (`robot`) rejects it: the contract expects `tobor`, while the mutant returns `robot`. The smallest distinguishing two-character input is `ab` → `ba`; the current suite has no two-character case, so this is a proposed additional case rather than a claim that the reference is incorrect. Empty input and a single character are not sufficient to distinguish this mutant.
