# R1.2 · Exhaustive XOR custody witness

This is an experiment with a separate synthetic archive key, not communication pad material. See the [custody matrix](failure-matrix.md) for the loss, theft and corruption assumptions.

From the repository root:

```sh
python3 -m experiments.recovery.xor
python3 -m unittest discover -s tests -p test_recovery_xor.py -v
```

The model enumerates every key `S` in the selected small bit domain and every equiprobable mask sample `R` independently of `S`. A holds `R`, B holds `S XOR R`. The two count matrices have one row per fixed key and one column per observed share value. For fixed `S=s`, the A entry for value `a` counts occurrences of mask `a`; the B entry for value `b` counts occurrences of mask `s XOR b`. Divide each entry by the number of mask samples for its conditional likelihood. No assumed key prior is needed to compare those likelihoods.

## Four-bit results

| Mask law | Trials reconstructing the exact key from both shares | Distinct conditional rows for A / B | Compatible key counts when only A / B survives |
| --- | --- | --- | --- |
| Every mask 0–15 equally likely | 256/256 | 1 / 1 | 16 / 16 |
| Deliberately biased: only masks 0–7, equally likely | 128/128 | 1 / 2 | 16 / 8 |

With uniform independent masks, every entry of both matrices is 1 (probability 1/16), for every key separately. Both shares reconstruct exactly because `R XOR (S XOR R) = S`. If one original is lost but the other remains readable, every domain key is compatible with any surviving value; no unique key can be recovered from that value alone. With the assumed lack of extra copies, whole key, or other key information, losing either original prevents exact recovery by the two-of-two scheme. Under any key prior independent of the mask, a single uniform-mask share leaves that prior unchanged; it does not make an initially nonuniform prior uniform.

For the negative control, the mask's highest bit is always zero. A is not uniform over the full domain, but still has the same conditional distribution for every key. B's highest bit now equals the key's highest bit: for example, observing B=8 allows keys 8–15 only. A's possible observations leave all 16 keys compatible; impossible A values are not observations. All 128 paired outcomes still reconstruct exactly. Even though B's marginal is uniform under an explicitly uniform key prior, its conditional distribution differs by key. Successful reconstruction or marginal uniformity alone therefore cannot establish single-share privacy.

The executable counts mask samples with repetitions as weighted by multiplicity, validates the toy domain, and checks reconstruction and conditional counts at widths 1, 2, 4 and 8. The eight-bit uniform case enumerates 65,536 pairs. Its five focused tests cover the conditional matrices, both loss directions, the high-bit control including B's misleading marginal uniformity, repeated samples, and out-of-domain input.

## Boundary and decision

This is not a random number generator, a share-authentication mechanism, a real master-key recovery utility or proof about a storage service. It assumes one honest sharing, independent mask/key, correct labels and unmodified values of the same sharing. A corrupt or substituted share can produce a wrong key with no alarm; external archive/version validation, trusted reconstruction and the common-custody failure cases still apply. Single-site loss makes this two-of-two construction unsuitable by itself for a requirement to recover after losing either site. A biased mask can leak even while reconstruction remains exact. An appropriate next study is the independently reviewed threshold implementation selection (R2.1), not a conclusion that any threshold design has been validated.
