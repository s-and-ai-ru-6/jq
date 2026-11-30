# Complexity:
# - Time: O(N + M log M), where N is string length (.phrase) and M <= N is the number of ASCII letters.
#   String upcasing and splitting are O(N). Filtering ASCII letters is O(N).
#   group_by(.) sorts M characters in O(M log M) and groups identical runs in O(M).
#   map(length == 1) and all evaluate over K <= 26 unique character groups in O(K).
# - Space: O(N) auxiliary space to hold character arrays and grouped runs.
# - Invariant: A string is an isogram iff every ASCII letter group has length exactly 1.
.phrase
| ascii_upcase
| . / ""        # split into array of characters
| map(select("A" <= . and . <= "Z"))
| group_by(.)
| map(length == 1)
| all
