# Hints

## Stopping translation at STOP codons

A STOP codon (`"UAA"`, `"UAG"`, or `"UGA"`) does **not** just mean "omit this codon from the output array". Per the contract, encountering a STOP codon must terminate translation immediately so that every remaining codon—valid or invalid—after it is ignored.

If your filter only filters out `"STOP"` (for example, skipping `"STOP"` in a stream instead of breaking out of the loop/stream), single-codon inputs like `""`, `"AUG"`, `"UUU"`, and even `"UAA"` will still pass, while multi-codon sequences with a STOP codon before another codon will fail.

### Diagnostic input

Test your filter on the smallest 6-nucleotide input with a STOP codon followed by a coding codon:

```json
{
  "strand": "UAGUGG"
}
```

- **Expected output:** `[]` (translation stops at `"UAG"` before `"UGG"` is translated)
- **Typical buggy output when skipping instead of stopping:** `["Tryptophan"]`
