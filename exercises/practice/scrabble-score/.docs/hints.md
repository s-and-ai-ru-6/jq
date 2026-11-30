# Choosing a Scrabble score representation

The reference builds a 26-slot array indexed by each uppercase character's
code point. For example, `C` has code point 67, so `$tiles[67]` is 3. This is
compact and makes each lookup a direct numeric index, but the positions are
less readable when checking or editing the score table.

Another approach is to keep a JSON object whose keys are lowercase letters
and whose values are scores, then look up each character by its string key.
For a worked example, `"cab"` becomes the lookups `c → 3`, `a → 1`, and
`b → 3`, for a total of 7. A direct-key table is easier to compare with the
exercise's one-letter/one-score mapping. It still stores the same 26 scores,
and string-key lookups and a per-letter traversal do work similar in scale to
the reference; it is not automatically faster. The complete comparison and
the shared case checks are in `work/R07-T046/`.

When choosing, prefer the representation that makes the mapping easiest for
you to audit. The reference first calls `ascii_upcase`, so both lowercase
`"cab"` and uppercase `"CAB"` score 7. A valuable letter is checked with
`"zoo"`, which scores 14.
