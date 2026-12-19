# I · Infrastructure and hybrid security

Where would a pad meaningfully improve a cybersecurity outcome? Compare independent symmetric secrets, modern authenticated encryption and hybrid post-quantum schemes against the same threats. Include use cases where a conventional system is preferable.

**Boundary.** Own the comparison baselines and operator guidance. Use documented configurations and isolated fixtures. The project does not test third-party systems.

## I1 · Define the comparison

Record which security property each candidate is intended to protect.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| I1.1 | done | F1.2 | [Application hypotheses](../applications.md) | List personal, team, emergency, storage, network and endpoint cases, alternatives and evidence that could change the judgment. |
| I1.2 | done | I1.1 | [Protocol property comparison](../../research/infrastructure/properties.md) | Compare verified Signal messaging, hybrid SSH and WireGuard with and without a separate per-peer secret. Distinguish key establishment, identity binding, forward secrecy, recovery after compromise and metadata. Link versioned evidence where available. |

## I2 · Quantify deployment tradeoffs

Determine whether the custody burden is justified independently for storage and network traffic.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| I2.1 | done | I1.2, B2.1 | [Matched synthetic storage comparison](../../research/infrastructure/storage.md) | Compare bulk pads with authenticated storage plus separate key custody for a synthetic disk or NAS. Count rewrites, snapshots, restores, theft exposure and retained key copies. |
| I2.2 | done | I1.2, B2.2, I2.3, I2.4, I2.5 | [Three matched workloads](../../research/infrastructure/networks.md) and [calculator](../../workloads/networks.py) | Reconcile matched administration, site-tunnel and onward web scenarios; compare peer changes, unattended restarts, bytes and provisioning trips using the common calculator. Identify end of protection at each hop and verify common-unit hand calculations and sensitivity; distinguish impossible pure-pad cases without claiming a field result. |
| I2.3 | done | I1.2, B2.2 | [Workload calculator](../../workloads/network_admin.py) and [schema](../../research/infrastructure/network-admin.md) | Implement reusable common input/count schema for directional bytes, peer changes, restarts and provisioning trips, and one synthetic remote administration scenario with identical workload across alternatives. Check no-traffic and restart controls and protection endpoints. Document shared schema before other scenario workers; no actual remote connections. |
| I2.4 | done | I2.3 | [Gateway workload](../../research/infrastructure/site-tunnel.md) and [fixture](../../workloads/site_tunnel.py) | Use the shared I2.3 calculator on a parameterized synthetic site-to-site workload with two-way flows, lost/restarted endpoint and peer changes. Check directional totals, refill/trips and hop termination with independent arithmetic; compare matched alternatives without real tunnel or traffic. |
| I2.5 | done | I2.3 | [Onward web demand](../../research/infrastructure/onward-web.md) and [fixture](../../workloads/onward_web.py) | Use I2.3 calculator for a synthetic forwarded-web workload with changing destinations and unattended restart; distinguish user-to-gateway from gateway-to-destination protection, fresh material vs computational key establishment, and exact accounting. Include an unprovisioned destination refusal; no live traffic. |

## I3 · Publish decision guides

Describe a repeatable choice for an operator and explicit reasons to revisit it.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| I3.1 | done | I2.2, F2.2 | [Isolated negotiation](../../research/infrastructure/negotiation.md) and [loopback fixture](../../experiments/infrastructure/negotiation.py) | Verify a chosen hybrid key agreement in an isolated loopback fixture. Record versions, fallback and separate authentication observations using disposable inputs. |
| I3.2 | done | I3.1, I2.1, R3.2, I3.3, I3.4 | [Cross-use-case guide](../../research/infrastructure/guide.md) | Give archive/backup decision criteria using R3.2 and I2.1, then compare the communications and remote-access criteria from I3.3/I3.4 in a matched cross-use-case decision matrix. Include identity verification, loss response, migration and cases where pads should be rejected. No operational approval. |
| I3.3 | done | C4.6, B2.1, F3.1 | [Communications decision guide](../../research/infrastructure/guide-communications.md) | Make a source- and evidence-linked communications decision guide for asynchronous messaging, urgent deadlines and secret provisioning. Give acceptance and rejection thresholds, identity and loss response, migration triggers and a counterexample to unsuitable use; retain all actual-tag/clock/durability limitations. No deployment recommendation. |
| I3.4 | done | I3.1, I2.2 | [Remote access decisions](../../research/infrastructure/guide-remote-access.md) | Make a separate remote-access decision guide grounded in the matched network and isolated hybrid evidence. Compare per-peer material, identity, compromised endpoint and restart cases; include loss/reissue and migration triggers and a case where pure pads lose. No live systems testing or operational approval. |

[All subprojects](../../ROADMAP.md) · [Contribution guide](../../CONTRIBUTING.md)
