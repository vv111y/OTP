# R3.1 · Recover after losing one site

The owner recovered the first dummy value from sites B and C after losing
access to A. A second generation passed all three pair checks. Even after
retirement, two previously copied first-generation shares still reconstructed
the first value. A stale copy of protected data could remain exposed.

## Run the isolated drill

Use a disposable offline directory outside the checkout. Follow the
[R2.2 setup](../../experiments/recovery/threshold.md) for the two regular
TypeScript files, minimal local package manifest and Node v24.24.0. Use
[drill.mjs](../../experiments/recovery/drill.mjs) as the entry point beside
`src`. Keep the directory free of installed packages, other inputs and
startup hooks. Compare both hashes with [R2.1](selection.md) independently.
From that directory run the following commands.

```sh
sha256sum src/index.ts src/csprng.ts
node --permission --allow-fs-read="$PWD" drill.mjs
```

Stop if the files, hashes, runtime or import resolution differ, any check
fails or a result line is missing. The witness verifies the same pins and
local Web Crypto adapter before loading the selected Privy source. It accepts
no user keys or files of shares. Record only the revision, environment,
roles, phase outcomes and exceptions. Exclude keys, shares and share digests.

## Operator and independent checker

1. **Agree on the record.** The operator identifies this dummy exercise,
   generation G1, two-of-three policy and sites A, B and C. The checker
   verifies the scope, source pins, identities, assigned sites and independent
   custody paths. One shared recovery account can defeat site separation.
   See the [failure matrix](failure-matrix.md).
2. **Declare A unavailable.** Suspend use of A and inventory possible copies.
   Unknown access warrants treating A as potentially copied. Collect only
   B and C. Check the current generation, distinct sites and indices, the
   exact 33-byte contents including the index, and provenance against an
   independently trusted inventory. Stop if fewer than two verified sites
   remain or if either check disagrees. Never guess which pair is genuine.
3. **Reconstruct in isolation.** Compare the full 32-byte result with the
   independent G1 test vector before authorizing any next step. A plausible
   length can hide corruption. The checker confirms that lost-site, single,
   duplicate and damaged submissions all fail.
4. **Stage a replacement.** Replace A with independent D. Issue a different
   dummy value under G2 with fresh shares at D, B and C. Keep G2 ineligible
   for ordinary recovery until D+B, D+C and B+C each reproduce G2 and the
   checker confirms all handoffs. Confirm the negative control rejects a
   valid D+B pair when the checker supplies the G1 expected value instead.
   If any required check fails, quarantine that issue
   and leave the transition unresolved. Do not retire the last working set
   on the strength of a partial test.
5. **Cut over once.** The fixture changes the current record from G1 to G2.
   Confirm B+C still works, then refuse mixed, retired and relabelled shares.
   Flag G1 as retired in the independent record and notify all custodians.
   Reconcile receipts for withdrawal of reachable originals, replicas and
   temporary media. Track A and unaccounted copies as residual exposure.
   Stop on uncertain cutover and reconcile against trusted history before
   any further use. End the isolated session and discard the dummy fixture.

## Observations on 19 December 2026

| Check | Observed result |
| --- | --- |
| A removed from the G1 custody map | B+C matched G1. All four invalid submissions stopped before combination. |
| G2 staged | Early ordinary use refused. All three staged pairs matched G2. |
| G2 D+B and matching G2 inventory, deliberately wrong expected value | Reached combination. Only the final comparison rejected the result. |
| G2 selected | B+C matched G2. Mixed, retired and relabelled submissions refused. |
| Separate control bypassing the operator checks | Copies of G1 A+B retained before the loss recovered G1 and differed from G2. |

The control represents a separate holder with **two** copies. Losing A
alone does not supply a second share. Reissuing shares of the same value
would leave that value accessible to the holder of the old pair. Changing
the value cannot revoke access to old copies that still depend on G1.

The expected public bytes are 0 through 31 for G1 and 255 down through 224
for G2. The witness passes copies to the splitter. Its private in-memory
inventory compares digests of issued shares with submissions. This assumes
trusted independent records and a single current generation. The library
provides neither that policy nor authenticated share provenance. The drill
models the sites, checker and cutover in one process. It establishes no
human custody, durable state, erasure, randomness quality or security of the
endpoint. No archive, backup image, communication state or pad material is
involved. [R3.2](../../docs/projects/recovery.md) separately requires a
verified dummy archive restore and actual rotation before retirement of
anything needed by that archive.
