# R1.1 · Archive key custody under loss, theft and corruption

Two-of-three sharing survives the loss of any one independent site. Two-of-two XOR requires both sites. **A single backup account that can read two distinct shares exposes the key in either design.**

## What counts as a share

Consider one synthetic archive key `S` of fixed length and one sharing of it. An honest dealer gives each site one labelled share. The owner can collect surviving shares. Assume trusted setup and reconstruction, no retained whole key and no extra copies unless specified. Exclude all communication material, counters and device images from backup and recovery.

- **Two-of-two XOR.** A holds a fresh uniform string `R` independent of `S` and of equal length. B holds `S XOR R`. XOR cancels the mask. For each possible key, each individual share has the same uniform distribution. See [Rosulek, construction 3.2.1](https://joyofcryptography.com/ss/).
- **Two-of-three Shamir.** Encode `S` in a public prime field large enough for every possible key and the distinct nonzero indices 1, 2, 3. A, B and C hold the respective points on `f(x) = S + a x` with fresh independent uniform `a` over the whole field, including zero. Any pair determines the intercept. For one observed point, each candidate key corresponds to exactly one possible slope. See [Shamir, §2](https://courses.csail.mit.edu/6.857/2018/files/L09-shamir.pdf).

For each row count distinct, genuine shares of the same set available to each party separately. Two suffice. Copies of A still count once. A single share can expose its label and length but adds no information about the key value under these assumptions ([NIST, split knowledge](https://csrc.nist.gov/glossary/term/split_knowledge)). A thief can accumulate shares over time.

## Independent sites

Each row starts afresh. Loss destroys a share without a read. Copying leaves the original in place. Removal gives the thief a readable share and denies the owner access. A represents any single site and AB any distinct pair. Owner columns show surviving shares and whether they suffice. The last column applies to both designs.

| Event | XOR owner | Shamir owner | Thief sees |
| --- | --- | --- | --- |
| No failure | AB, yes | ABC, yes | Nothing |
| Lose A | B, no | BC, yes | Nothing |
| Lose A and B | None, no | C, no | Nothing |
| Copy A | AB, yes | ABC, yes | A alone |
| Copy A and B | AB, yes | ABC, yes | AB, full key |
| Remove A | B, no | BC, yes | A alone |
| Remove A and B | None, no | C, no | AB, full key |
| Lose A and copy B | B, no | BC, yes | B alone |
| Lose A and remove B | None, no | C, no | B alone |
| Copy A and remove B | A, no | AC, yes | AB, full key |

## Two sites share a backup provider

A and B each keep a local original and send a readable duplicate to provider P. One account controls both backups. C remains independent. P itself can reconstruct the key throughout this arrangement while it holds both copies. The last column tracks a separate intruder.

| Event | XOR owner | Shamir owner | Intruder sees |
| --- | --- | --- | --- |
| P offline, originals intact | AB, yes | ABC, yes | Nothing |
| Local A and B lost, P returns both copies | AB, yes | ABC, yes | Nothing |
| Local A and B lost, P unavailable | None, no | C, no | Nothing |
| Intruder copies both backups, originals intact | AB, yes | ABC, yes | AB, full key |
| Intruder takes both backups after both local losses | None, no | C, no | AB, full key |

If both sites also require P to unlock their local copies, one outage alone leaves the owner with the same result as losing A and B. Check who can actually read or deny each copy. Independent decryption credentials outside P would change the read assumption.

## One corrupted share

Return to independent sites. Change A's value without changing its label or length. Assume no adversary reads a share. Corruption alone discloses no key in these trials.

| Evidence available | XOR owner | Shamir owner |
| --- | --- | --- |
| An independent check identifies A as bad | B alone cannot recover | Discard A and recover from BC |
| No check identifies the bad share | A changed bit flips the same key bit with no alarm | BC still gives the original, but the owner cannot reliably identify that pair. Checking all three points detects inconsistency. |
| Only altered A and genuine B presented | Wrong candidate, no built-in warning | Wrong candidate. A format check can reject some values, but no third point exposes disagreement |

**Check the ambiguity by hand.** Take a four-bit dummy key 5 and `f(x) = 5 + 3x mod 17`. The three values are 8, 11 and 14. Replace 8 with 9. Compute the intercept of each pair as `(x₂ y₁ − x₁ y₂) / (x₂ − x₁)` in the field. AB gives 7, AC gives 15 and BC gives 5. All three fit the key format. Each is consistent with exactly one bad share. A reviewer knows which value changed because the trial specified it. The operator lacks that evidence.

Require independent evidence binding shares or the recovered key to the intended archive and version before trusting a candidate. Stop on unresolved disagreement. This matrix assumes no such validation mechanism. It establishes neither archive integrity nor protection against a compromised recovery endpoint. No implementation or storage service was tested.
