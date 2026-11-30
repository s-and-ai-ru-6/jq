# Hints

## General

- An anagram must be an actual permutation of the letters in the subject word: it cannot be identical to the subject word itself, even when considering differences in letter case.
- A common mistake is relying solely on sorted character sequences or character frequency maps. While two identical words have identical sorted characters, the specification explicitly dictates that a word is never an anagram of itself.
- For example, with subject `"cat"` and candidates `["cat", "act"]`, both words sort to `["a", "c", "t"]`, but only `"act"` is an anagram of `"cat"`. Make sure your match condition discards candidates whose normalized representation matches the normalized subject before admitting them as anagrams.
