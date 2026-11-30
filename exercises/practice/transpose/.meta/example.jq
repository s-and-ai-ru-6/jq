# Drop nulls from the end of an array.
# After jq's `transpose`, a trailing null means the original row ended before
# this column, so there is no character to contribute (the output row is shorter).
def rtrim_nulls:
    if .[-1] == null
    then .[:-1] | rtrim_nulls
    else .
    end;

# Convert a transposed column (codepoints + nulls) back to a string.
# Two kinds of null can appear after `transpose`:
#   - trailing null  → original row was absent at this column; drop it (rtrim_nulls)
#   - interior null  → a shorter row ended, but a longer row continues; the spec
#                      requires a space here, so we substitute codepoint 32 (`. // 32`)
def restringify:
    rtrim_nulls       # remove cells beyond the original row's end
    | map(. // 32)    # interior gaps become space (codepoint 32)
    | implode;

.lines | map(explode) | transpose | map(restringify)
