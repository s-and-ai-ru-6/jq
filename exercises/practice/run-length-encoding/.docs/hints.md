# Hints

When encoding, count the complete run before deciding how to write it. A run of one character is written as the character alone; a run of two or more characters is written as its decimal count followed by the character.

For example, `"AABBBCCCC"` becomes `"2A3B4C"`, while `"XYZ"` stays `"XYZ"`. Do not emit a count of `1`: that changes the exercise's compact representation. Empty input produces empty output.
