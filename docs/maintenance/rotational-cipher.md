# Rotational cipher reference

The `makeMap` helper rotates the lowercase alphabet by `shiftKey`, then walks the 26 source positions. At each position it adds two mappings: lowercase-to-lowercase and uppercase-to-uppercase. Characters outside those 52 letters are intentionally absent from the map and are preserved by `rotate` through its `// $char` fallback.

The refactor names the alphabet, shifted alphabet, index, source letter, and target letter explicitly. The short comment records the invariant: each alphabet position produces one lowercase and one uppercase mapping. The JSON interface and behavior remain unchanged.

Run `python3 work/R07-T044/check.py` from the repository root. The checker retrieves the original reference from base commit `9b918b80c54b40561fbd535446bad298848adfeb`, validates both baseline and refactored implementations in isolated copies, and requires identical Bats output for every enabled case. The named cases include shift 0 (`a` → `a`), shift 1 (`a` → `b`), and shift 26 (`a` → `a`).

Requirements: Python 3, Git, jq 1.8, Bats, Bash 4 or newer, and GNU grep.
