# Understanding the Say Hi! test

The generated Say Hi! case sends the empty JSON object `{}` to the jq program.
The exercise does not require a field from that object: the reference expression
evaluates to the string `Hello, World!`.

| Input | Required result | Why |
|---|---|---|
| `{}` | `Hello, World!` | The reference expression returns this literal string without reading an input field. |

The test runs jq with `-r`, so the string is printed as plain text, without JSON
quotation marks. The expected output is exactly:

```text
Hello, World!
```

This case specifies the output for the supplied empty-object input. It does not
define behavior for unrelated input shapes, extra output values, or error cases.
There is only one canonical test case, so no ordering rule between multiple
outputs is involved.
