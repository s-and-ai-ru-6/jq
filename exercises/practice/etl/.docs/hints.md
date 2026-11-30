# Constructing the ETL result

The reference turns the score-to-letters object into entries with `to_entries`,
then uses `[]` to emit one item per score and one item per letter. It constructs
one `{key, value}` object for each letter, sorts those objects by their new
lowercase key, and collects them with `from_entries` into the requested
letter-to-score object.

For a small input, `{"1":["A","E"],"3":["B"]}` becomes
`{"a":1,"b":3,"e":1}`. The score starts as the object key, so `tonumber`
converts it to a JSON number; each letter becomes a lowercase object key.

```sh
jq ' [.legacy | to_entries[] | {key: (.value[] | ascii_downcase), value: (.key | tonumber)}] | sort_by(.key) | from_entries'
```

Input:

```json
{"legacy":{"1":["A","E"],"3":["B"]}}
```

Output:

```json
{"a":1,"b":3,"e":1}
```

The `[]` operators produce a stream. If the objects are not collected and
combined, each letter mapping is emitted as a separate result rather than as
one mapping. For example, the contrasting expression
`[.legacy | to_entries[] | .value[] | ascii_downcase]` returns
`["a","e","b"]`: it has emitted letters, but has not built score pairs or
the final object. See the jq manual sections on
[`to_entries` / `from_entries`](https://jqlang.org/manual/#to_entries-from_entries),
[`[]`](https://jqlang.org/manual/#array-object-value-iterator), and
[`ascii_downcase`](https://jqlang.org/manual/#ascii_downcase).
