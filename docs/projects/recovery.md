# R · Recovery keys and threshold custody

Help an operator recover the key to a protected archive after losing a location without letting a single custodian reveal it. A recovery system must never reconstruct a spent pad or roll a sender back.

**Boundary.** Own custody and recovery of a separate, synthetic master key. Keep archival encryption, share integrity, availability and endpoint compromise as separate claims. See the [two-share example](../applications.md).

## R1 · Model custody options

Show why a site-loss guarantee can fail when sites share dependencies.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| R1.1 | done | F1.2 | [Custody failure matrix](../../research/recovery/failure-matrix.md) | Tabulate two-of-two XOR and two-of-three threshold custody under single and paired loss or theft. Add a common backup provider and one corrupted share. Separate disclosure from recoverability. |
| R1.2 | done | R1.1 | [Exhaustive XOR witness](../../experiments/recovery/xor.py) and [evidence](../../research/recovery/xor.md) | Enumerate a tiny synthetic domain. Demonstrate uniform single-share distributions, exact reconstruction and the effect of losing either share. Include a deliberately biased control. |

## R2 · Validate a threshold design

Evaluate an existing reviewed implementation with documented assumptions.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| R2.1 | done | R1.2 | [Candidate decision](../../research/recovery/selection.md) | Assess existing Shamir implementations for review history, portability, randomness, share authentication and offline reconstruction. Record a rejection if none qualify. |
| R2.2 | done | R2.1 | [Offline trial](../../experiments/recovery/threshold.md) and [witness](../../experiments/recovery/threshold.mjs) | With a vetted candidate and dummy secret, test every pair, single shares, duplicates, mixed sets and corruption. Identify whether detection is provided separately and how reconstruction is checked. |

## R3 · Run a recovery drill

A second operator can follow the procedure without restoring communication state.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| R3.1 | done | R2.2 | [Lost-site procedure](../../research/recovery/drill.md) and [offline drill](../../experiments/recovery/drill.mjs) | Document isolated reconstruction, operator checks, reissue and retirement. Simulate a lost site and show why old shares remain a risk. |
| R3.2 | done | R3.1, I2.1 | [Archive restoration](../../research/recovery/restore.md) and [fixture](../../experiments/recovery/restore.py) | Restore a dummy archive and verify content and key rotation. Show the archive, backup images and recovery steps exclude live pad material and its counters. |

[All subprojects](../../ROADMAP.md) · [Contribution guide](../../CONTRIBUTING.md)
