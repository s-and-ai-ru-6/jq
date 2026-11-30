# Anagram Exercise Maintenance

## Mutant Specification & Regression Analysis

### Mutant Details
- **Target Filter**: `def matches($subj; $code)` in `exercises/practice/anagram/.meta/example.jq`
- **Original Implementation**:
  ```jq
  def matches($subj; $code):
      (ascii_upcase != $subj) and (encode == $code);
  ```
- **Mutated Implementation**:
  ```jq
  def matches($subj; $code):
      (encode == $code);
  ```
- **Description**: The mutant removes the non-identity guard `(ascii_upcase != $subj)`, failing to check whether a candidate word is identical to the target subject word.

### Behavior Across Baseline Test Cases
| Test Description | Original Reference | Mutated Reference | Status |
| :--- | :--- | :--- | :--- |
| `no matches` | Passed (`[]`) | Passed (`[]`) | Agrees |
| `detects two anagrams` | Passed (`["lemons","melons"]`) | Passed (`["lemons","melons"]`) | Agrees |
| `does not detect anagram subsets` | Passed (`[]`) | Passed (`[]`) | Agrees |

### Rejecting Test Case
- **Test ID (tests.toml)**: `68934ed0-010b-4ef9-857a-20c9012d1ebf`
- **Test Description**: `words are not anagrams of themselves`
- **Test Input**:
  ```json
  {
    "subject": "BANANA",
    "candidates": ["BANANA"]
  }
  ```
- **Expected Output**: `[]`
- **Mutant Actual Output**: `["BANANA"]` (fails assertion)

### Minimal Rejecting Input
- **Minimal Input Allowed by Specification**:
  ```json
  {
    "subject": "a",
    "candidates": ["a"]
  }
  ```
- **Expected Result**: `[]`
- **Mutant Result**: `["a"]`
