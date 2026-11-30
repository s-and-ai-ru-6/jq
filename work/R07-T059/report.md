# R07-T059 Verification Report

## Tool Versions

- `git`: `git version 2.54.0 (Apple Git-157)`
- `jq`: `jq-1.8.2`
- `grep`: `ggrep (GNU grep) 3.12`
- `bats`: `Bats 1.14.0`
- `bash`: `GNU bash, version 5.3.20(1)-release (aarch64-apple-darwin27.0.0)`
- `python3`: `Python 3.14.7`

## Cases (a to e)

- **a_real_reference**: **PASS** (exit `0`, hashes identical: `True`, tempdirs cleaned: `True`)
- **b_failing_reference**: **PASS** (exit `1`, hashes identical: `True`, tempdirs cleaned: `True`)
- **c_empty_tests**: **PASS** (exit `1`, hashes identical: `True`, tempdirs cleaned: `True`)
- **d_child_nonzero**: **PASS** (exit `2`, hashes identical: `True`, tempdirs cleaned: `True`)
- **e_interrupted_sigterm**: **PASS** (exit `143`, hashes identical: `True`, tempdirs cleaned: `True`)

## Exercise File SHA-256 Hashes (Unchanged Before & After All Runs)

- `.docs/instructions.append.md`: `d7647ba9a064fd3a165105f3ab12fd9a8c41b7ee37a392545e96a37399de911c`
- `.docs/instructions.md`: `e464f1bd3e42bf17ab476930a9d95e48623e62c3bffb85626a467b91ecb13945`
- `.docs/introduction.md`: `f3469e1bc3e0d5cf6ea7acbe420e4349b7ea81e910954cca17d05fd2e0c3d639`
- `.meta/config.json`: `4f94343cf98dc03b7524409abad5083193941432981e8c2b1f37f923aa6e4a35`
- `.meta/example.jq`: `ccfd60dba17f0c2530197649c6245887c6156ed2ed49bca2925dededbc598ba9`
- `.meta/template.j2`: `6f772c9a28db14987ae081ee1218b1ce2a577a7c1c68d723a94c093cf1177844`
- `.meta/tests.toml`: `27aa2440fe0e6b2bbd029eb31a82ecccad5223ef6b3267a77343c7402d511aba`
- `bats-extra.bash`: `9096142dd293f22caaea2a358afcb91edd9f19dd45924fe6d058dc434a80d091`
- `bats-jq.bash`: `debeaf963916751145a320d7d6d01557b1b092341a98299737f33400dd2a7f5d`
- `flower-field.jq`: `f8200a1bca5047e466c2d01aafa48aae819243453000300dfaad5d7d9d2f0b82`
- `test-flower-field.bats`: `2e26909becefb41f6de477d09fc849307f594c93ca848e166d2112e380df14b3`
