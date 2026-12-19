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

## B3 · Estimate field costs

Identify where provisioning dominates storage, labour, bandwidth or device cost.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| B3.1 | open | B2.2, E2.2 | `research/costs/replenishment.md` | Use measured entropy throughput to estimate replenishment time. Report usable throughput, copying time, number of pairs, labour and replenishment trips for two workloads. Vary the dominant cost. |
| B3.2 | open | B3.1, I2.2, C3.2 | `research/costs/comparison.md` | Compare the same workloads and deadlines across feasible options. Publish break-even assumptions and at least one case where a pad loses. |

[All subprojects](../../ROADMAP.md) · [Contribution guide](../../CONTRIBUTING.md)
