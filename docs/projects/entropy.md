# E · Physical entropy and offline provisioning

Study physical sources, independent streams, extraction and two-party distribution. A pad needs a defensible supply of fresh secret entropy. Passing statistical checks alone cannot establish uniformity, independence or secrecy.

**Boundary.** Own generation through paired handoff, renewal and quarantine. Give the lifecycle team an opaque batch identity, direction, purpose and usable length. Keep raw operational samples and pad contents out of logs. Use [NIST SP 800-90B](https://csrc.nist.gov/pubs/sp/800/90/b/final) as an entropy-source reference.

## E1 · Specify a source model

A reviewer can trace each proposed output bit back to a physical assumption.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| E1.1 | done | F1.2 | [Source comparison](../../research/entropy/sources.md) | Compare two candidate physical processes. For each list observer knowledge, common-mode failure, restart behaviour, environmental sensitivity and a reason to reject it. |
| E1.2 | done | E1.1 | [Illustrative entropy budget](../../research/entropy/budget.md) | Calculate a conservative conditional min-entropy budget for an illustrative block, conditioning loss and distance from uniform. State the extractor and seed assumptions. |
| E1.3 | done | E1.2 | [Synthetic extractor](../../reference/entropy/extractor.py) and [checks](../../research/entropy/extractor.md) | Implement a bounded seeded universal-hash reference for synthetic bit blocks, with explicit dimensions, bit order and seed length, independent known-answer calculation and exhaustive small-domain collision control. Show predictable output with a dependent/degenerate seed and reject malformed inputs; state conditional min-entropy assumptions, no production entropy or pad generation. |

## E2 · Measure and fail safely

Characterize throughput and shutdown conditions, including intermittent failures.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| E2.1 | done | E1.2 | [Health monitor](../../experiments/entropy/health.py) and [evidence](../../research/entropy/health.md) | Use deterministic traces to exercise startup, continuous checks, a stuck source, bias and restart. Report false alarms and an undetected fault. |
| E2.2 | open | E2.1, D1.2 | `research/entropy/bench.md` | Record a disposable bench run with temperature, sampling rate, restart results, estimated usable rate and uncertainty. Publish aggregate evidence only. |
| E2.3 | done | E1.3, E2.1 | [Batch ledger](../../experiments/entropy/conditioning.py) and [evidence](../../research/entropy/conditioning.md) | Compose synthetic streaming health/quarantine with reference extraction and an auditable batch ledger. Check whole staged-batch discard on alarm, interrupted/restarted batch and new identity, exact raw/conditioned/quarantined byte counts and no release after failed health. Do not estimate physical entropy or close E2.2. |

## E3 · Provision and replenish

Two operators can reject mismatched dummy batches and retire a lost batch.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| E3.1 | done | E2.1, L2.3 | [Offline ceremony](../../research/provisioning/ceremony.md) | Specify offline pairing, identity checks, separate pools per direction and purpose, custody, interruption, quarantine and reissue. Explain what a hidden extra copy defeats. |
| E3.2 | open | E3.1, E2.2, D2.1 | `experiments/provisioning/drill.md` | Rehearse normal, swapped, interrupted and lost-device handoffs with disposable material. Report operator errors, time and whether an old batch can return. |
| E3.3 | done | E3.1 | [Manifest validator](../../experiments/provisioning/manifest.py) and [controls](../../research/provisioning/manifest.md) | Implement reusable dummy batch/partition manifest and handoff state validation against the E3.1 ceremony. Positive paired match and negative swapped direction/purpose, conflicting identity, duplicate/reused batch, interrupted and lost handoff; refuse reactivation and state which hidden copies defeat it. No actual key transfer, operator measurement or physical E3.2 credit. |

[All subprojects](../../ROADMAP.md) · [Contribution guide](../../CONTRIBUTING.md)
