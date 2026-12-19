# R2.2 · Offline two-of-three recovery

All three pairs recovered each of two independently known 32-byte dummy values.
A complete, correctly sized return value alone was insufficient evidence of a match.

## Reproduce

Use the [R2.1 source selection and pins](../../research/recovery/selection.md).
Stage exactly `src/index.ts` and `src/csprng.ts` from Privy
[revision b59534d](https://github.com/privy-io/shamir-secret-sharing/tree/b59534d03e66d44ae36fc074aaf0684aa39c7505)
in a fresh directory outside the checkout. Use regular files and no installed packages.
Copy [threshold.mjs](threshold.mjs) beside the `src` directory. From that isolated
directory, offline, run the following with Node v24.24.0.

```sh
printf '%s' '{"name":"shamir-secret-sharing","type":"module","exports":{"./csprng":"./src/csprng.ts"}}' > package.json
sha256sum src/index.ts src/csprng.ts
node --permission --allow-fs-read="$PWD" threshold.mjs
```

Both SHA-256 values matched R2.1. Before importing the candidate the witness checks
the pins and resolves the sole import to the local adapter. It exercised that adapter
using Web Crypto `getRandomValues` and loaded the TypeScript entry point directly.
This tests the selected source path only. No package installation or build was used.

## Observations · 19 December 2026

The witness keeps the original public byte sequences 0 through 31 and 255 down
through 224 separate from the copies passed to `split(value, 3, 2)`. Each output
share has 32 data bytes followed by its one-byte index. The fixture compares
`combine` results byte for byte to the expected original, or to both originals
for a mixed pair. The library receives no expected bytes. No shares are logged.

| Inputs | Library result in this run | Independent comparison |
| --- | --- | --- |
| Pairs 1+2, 1+3, 2+3 by position in each set | 6 returns of 32 bytes | All 6 matched their originals |
| Every single share | 6 refusals on count | No result |
| Every share with an identical copy | 6 refusals on duplicate index | No result |
| Every pair with one share shortened by one byte | 6 refusals on unequal length | No result |
| Every pair with a one-bit data error in one share, index intact | 6 returns of 32 bytes | All 6 differed from their original |
| All 3 × 3 cross-set pairs | 9 returns of 32 bytes | None matched either original |

The share indices are randomly selected. In another run an equal index across
sets triggers the duplicate check. The two mixed counts must sum to nine.
A duplicate refusal identifies an index collision only. It does not identify
which set a share belongs to.

The expected dummy bytes are a test oracle. This fixture supplies no operational
integrity check. A recovery procedure would need independent authenticated evidence
for the share contents, index, set, archive and version, plus a trusted check of
the reconstructed result before use. This run establishes neither randomness
quality, custody independence, archive restoration nor suitability for real keys.
No communication state or pad material enters the experiment.
