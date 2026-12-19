# B · Capacity, economics and use cases

How much fresh secret material is needed between meetings? Compare the limiting resource for families, researchers, emergency teams, media users and operators.

**Boundary.** Own workload definitions, units, cost assumptions and comparisons. Supply named inputs to the other subprojects. Never infer hardware lifetime from a division of byte counts.

## B1 · Reproduce capacity estimates

Anyone can change the traffic assumptions and rerun a calculation.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| B1.1 | done | - | [Calculator](../../capacity.py) | Reproduce five one-way decimal 1 TB examples and count complete days until the first pool is depleted. |
| B1.2 | done | B1.1 | [Two-way example](../capacity.md) | Show the effects of framing, cover traffic, padding, authentication, abandoned reservations and separate directions. |

## B2 · Define comparable workloads

A proposed use case can fail a test before a device is built.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| B2.1 | done | B1.2 | [Text workload profiles](../../workloads/messages.json) | Specify personal, small R&D team and emergency text scenarios. Give participants, distribution opportunities, daily payload, burst, deadline and a measurable rejection threshold in each. |
| B2.2 | done | B2.1 | [Media profiles](../../workloads/media.json) and [accounting](../media-workloads.md) | Use one documented schema for three synthetic fixtures: file, voice and video. Specify bytes and time units, packetization, direction, coding rate, loss and quality/deadline assumptions. Distinguish public frame bytes and wire tags from fresh data and authentication secret consumption; state saved-frame versus fresh retry assumptions. Calculate per-direction frame and pad consumption and cross-check each fixture against the calculator with matching assumptions. Do not assume v1 can carry binary media. No field measurements assumed. |
| B2.3 | done | B2.2, C3.4, C3.2 | [Encoded costs](../../research/costs/encoded-workloads.md) and [calculator](../../workloads/encoded.py) | Use actual reviewed binary profile and voice/video trace accounting to recompute matched file/voice/video data and auth demand, including encoding, chunk headers, cancellation/feedback and maximum-record rounding. Preserve B2.2 estimates as baseline and reconcile differences with exact counts. No measured throughput or QoS claim. |

## B3 · Estimate field costs

Identify where provisioning dominates storage, labour, bandwidth or device cost.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| B3.1 | open | B2.2, E2.2, B3.3 | `research/costs/replenishment.md` | Use measured entropy throughput to estimate replenishment time with B3.3 model. Report usable throughput, copying time, number of pairs, labour and replenishment trips for two workloads. Vary the dominant cost; no substitute for measured throughput. |
| B3.2 | open | B3.1, I2.2, C3.2, B3.4 | `research/costs/comparison.md` | Compare the same workloads and deadlines across feasible options. Publish break-even assumptions and at least one case where a pad loses. Reconcile B3.4 conditional thresholds with measured B3.1 inputs rather than treating them as field evidence. |
| B3.3 | done | B2.2 | [Replenishment calculator](../../workloads/replenishment.py), [hand checks](../../research/costs/logistics.md) and [tests](../../tests/test_replenishment.py) | Implement a reusable dimensioned replenishment logistics model parameterized by usable entropy rate, copy rate, custody copies, pair count, refill threshold, labour and trip time. Check zero/insufficient rates, finite and exact hand-calculated cases for two workloads and show a sensitivity bound. Inputs illustrative, no measured throughput or cost credit; B3.1 remains measured. |
| B3.4 | done | B3.3, B2.3, I2.2 | [Conditional thresholds](../../research/costs/conditional-break-even.md), [calculator](../../workloads/break_even.py) and [tests](../../tests/test_break_even.py) | Derive parameterized break-even thresholds for the matched encoded communications and network workloads using B3.3 logistics and I2.2 alternatives. Vary usable entropy rate, copy/transport rate, labour and deadline; independently check at least two cases on either side of a boundary and an infeasible case. Distinguish unknown measured inputs, conditional costs and actual feasibility; no field or procurement claim. |

[All subprojects](../../ROADMAP.md) · [Contribution guide](../../CONTRIBUTING.md)
