# L · Allocation, storage and retirement

Can a sender use the same pad position twice after a restart, restoration or live clone? Can it retire consumed material without exposing unused material?

**Boundary.** Own the identity and state of each interval from reservation through retirement. Authentication and delivery decide packet semantics. Hardware work must establish any assumed atomic or irreversible step.

## L1 · Model restoration between calls

The model must detect deliberate reuse and expose its trust assumption.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| L1.1 | done | - | [Experiment 01](../01-allocation.md) | Show the local-counter counterexample and the limit of an independent ledger that can itself be restored. |
| L1.2 | done | L1.1 | [Regression suite](../../tests/test_allocation.py) | Check 4,096 bounded schedules, interval bounds, both negative controls, a two-worker run, exhaustion and ambiguous outcomes. |

## L2 · Copy a live reservation

[Experiment 02](../02-live-snapshot.md) is split into three contributions. A copied permission to output can outlive the operation that granted it.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| L2.1 | done | L1.2 | [Live copy model](../../experiments/lifecycle/live.py) | Split reservation from emission and reproduce a shortest trace that uses one interval for two distinct operations after cloning. An external observer must detect it. |
| L2.2 | done | L2.1 | [Emission comparison](../../experiments/lifecycle/emission.py) | Compare independent emission with a split check and action. Include a lost response, an ordinary success and a saved-packet retransmission. |
| L2.3 | done | L2.2 | [Matched search and decision](../../research/lifecycle/live-results.md) | Enumerate the bounded traces. Record horizon, event alphabet, paths, progress, reuse and wasted capacity. State the required hardware property. |

## L3 · Separate retirement from destruction

Record evidence of both logical consumption and physical residue.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| L3.1 | done | L2.3, E3.1 | [Storage contract and fault table](../../research/lifecycle/storage.md) | Specify how batch identities, partitions and high-water marks survive partial writes, exhaustion and rollback. Include a fault table for stale metadata. |
| L3.2 | open | L3.1, D2.1 | `experiments/lifecycle/power.md` | Cut power in a disposable fixture at each persistence boundary. Compare externally observed releases with committed ranges, including torn writes and full storage. |
| L3.3 | open | L3.2 | `research/lifecycle/erasure.md` | Compare logical deletion, inaccessible copies and physical sanitization on the chosen medium. Account for wear levelling, replicas and residual exposure using [NIST guidance](https://csrc.nist.gov/pubs/sp/800/88/r2/final). |
| L3.4 | done | L3.1, E3.3 | [Storage fault model](../../experiments/lifecycle/storage_faults.py) and [observations](../../research/lifecycle/storage-faults.md) | Exercise the L3.1 metadata/commit contract with a reusable explicit fault model: partial writes, mixed/stale snapshot, uncertain outcome, exhaustion and full store. Distinguish durable versus lost state; compare external observed intervals and verifier debits, including a deliberately rollbackable control. Retain safe halt on uncertainty. No disk-durability or power-loss claim; L3.2 still requires a board. |

[All subprojects](../../ROADMAP.md) · [Contribution guide](../../CONTRIBUTING.md)
