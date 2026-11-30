# Hints

## General

### Object construction and key lookup in jq

In jq, you can store a lookup table as an object literal (`{key: value, ...}`) and read a value dynamically with `.[$key]`.
For this exercise, a lookup object lets you map each planet name to its orbital period, and checking the key before dividing lets you reject an unknown planet with a clear error.

When a key is present in the object, `has` returns `true` and `.[key]` returns its value:

```sh
jq -nc '{"apple": 3, "banana": 5} | [has("banana"), .["banana"]]'
```

Expected output:

```text
[true,5]
```

When a key is missing, `has` returns `false` and `.[key]` returns `null`:

```sh
jq -nc '{"apple": 3, "banana": 5} | [has("mango"), .["mango"]]'
```

Expected output:

```text
[false,null]
```

#### Why the outputs differ and the common pitfall

Looking up a missing key with `.[key]` does not raise an error — it silently returns `null`.
If you divide by that `null` later, jq fails with a confusing `"number and null cannot be divided"` error instead of the error message the invalid-planet test expects.

Using `has` checks whether the key actually exists in the object, so your program can fail deliberately when an unknown planet is given.
Note also that `.[key]` alone cannot distinguish a missing key from a key whose stored value is `null`, whereas `has` can.

#### Further reading

- [Object construction (`{...}`)](https://jqlang.org/manual/v1.8/#object-construction)
- [Object index (`.[key]`)](https://jqlang.org/manual/v1.8/#object-index)
- [`has(key)`](https://jqlang.org/manual/v1.8/#has)
