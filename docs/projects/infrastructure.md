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
| I2.2 | open | I1.2, B2.2 | `research/infrastructure/networks.md` | Model administration, a site tunnel and onward web traffic. Count peer changes, unattended restarts, bytes and provisioning trips. Identify the end of protection at each hop. |

## I3 · Publish decision guides

Describe a repeatable choice for an operator and explicit reasons to revisit it.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| I3.1 | open | I2.2, F2.2 | `research/infrastructure/negotiation.md` | Verify a chosen hybrid key agreement in an isolated loopback fixture. Record versions, fallback and separate authentication observations using disposable inputs. |
| I3.2 | open | I3.1, I2.1, R3.2 | `research/infrastructure/guide.md` | Give decision criteria for communications, remote access and encrypted backups. Include identity verification, loss response, migration triggers and cases where pads should be rejected. |

[All subprojects](../../ROADMAP.md) · [Contribution guide](../../CONTRIBUTING.md)
