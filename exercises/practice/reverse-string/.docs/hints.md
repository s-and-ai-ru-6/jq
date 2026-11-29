# Hints

## Check the order of the characters

The contract reverses the sequence of characters and keeps each character exactly as supplied. A useful diagnostic is a short, non-palindromic input: `ab` must become `ba`. An empty string remains empty, while a one-character string cannot reveal an ordering mistake.

In jq, `split("")` represents a string as an array of its characters. When debugging a `reduce`, trace the accumulator after each character and ask whether the next character is added to the front or the end. For example, preserving the input order would return `robot`; the required result for that input is `tobor`. Capitalization and punctuation are characters too, so they move with their original case and symbol unchanged.
