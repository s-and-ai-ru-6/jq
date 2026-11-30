# Run-length encoding regression note

The encoding contract omits a count for a run of length one and prefixes runs of two or more characters with their decimal length. The deliberate mutant reverses the reference condition from `$count == "1"` to `$count != "1"`.

The existing canonical cases reject this mutant:

| Canonical case UUID | Input | Expected output | Why it rejects the mutant |
|---|---|---|---|
| `52012823-b7e6-4277-893c-5b96d42f82de` — single characters only are encoded without count | `XYZ` | `XYZ` | The mutant incorrectly prefixes each singleton with a count |
| `b7868492-7e3a-415f-8da3-d88f51f80409` — string with no single characters | `AABBBCCCC` | `2A3B4C` | The mutant omits the counts required for repeated runs |

The first case is the smallest useful singleton-only counterexample. The second confirms that repeated runs still require their counts. No new canonical test is needed because the existing suite already distinguishes the mutant.

Run `python3 work/R07-T043/check.py` from the repository root. It validates the reference and mutant in separate temporary copies, checks the full TAP count, identifies the rejecting named cases, records tool versions and expected/actual outputs, and verifies that the learner solution remains unchanged.
