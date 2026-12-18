# C · Communications software and relays

Build interoperable prototypes, starting with asynchronous two-party text and extending to group membership, alerts, files and real-time media. Keep a networked phone or computer outside the plaintext boundary.

**Boundary.** Own wire formats, the reference sender and receiver, and transport adapters. Consume allocation and verification decisions through explicit interfaces. The relay sees opaque packets and the metadata documented for each transport.

## C1 · Design a portable envelope

Implementers can agree on exactly what travels across the trust boundary.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| C1.1 | done | F1.2 | [Text envelope v1](../../specs/communications/envelope.md) | Define one length-delimited text envelope with field widths, units, upper limits and error handling. Mark public, encrypted and authenticated fields and give one synthetic example. |
| C1.2 | done | C1.1, A1.1 | [Text frame codec](../../experiments/communications/codec.py) | Round-trip the example and reject a truncated, ambiguous, oversized or wrong-version packet before requesting protected processing. |

## C2 · Build the asynchronous reference path

Two independent dummy endpoints exchange synthetic text over a relay that may be malicious.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| C2.1 | open | C1.2, L2.3, A2.2 | `reference/communications/exchange.py` | Implement an executable XOR sender and receiver with public known-answer vectors, separate ranges per purpose and a symbolic authenticator. Verify exact encryption and decryption. Exercise one send in each direction, retry and exhaustion. Keep plaintext off the relay. |
| C2.2 | open | C2.1, B2.1 | `experiments/communications/relay.py` | Delay, drop, duplicate and reorder envelopes. Compare bytes, timing and delivery observations for text and a stale emergency alert. Record what the relay can infer. |
| C2.3 | open | C2.2, A3.2 | `reference/communications/interop.py` | Run two separate processes using the reference tag generator and verifier. Exchange encoded bytes and check exact accepted output, altered frames and replay refusals. Publish a reproducible transcript. |

## C3 · Test wider communication patterns

Show which parts of the original model survive new formats and participants.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| C3.1 | open | C2.3, B2.2 | `experiments/communications/files.py` | Reassemble a synthetic file with a missing, repeated and reordered chunk. Check whole-file completeness, cancellation and pad use. |
| C3.2 | open | C3.1 | `experiments/communications/media.py` | Replay voice and video packet traces. Measure deadline misses, pad depletion, jitter and failure under loss for the two named profiles. |
| C3.3 | open | C2.3, E3.1 | `research/communications/groups.md` | Compare pairwise fan-out and a proposed small-group scheme. Trace a join and departure, material replacement and the limitations of shared-key sender attribution. |

## C4 · Extend message and coordination profiles

Build on the [layer separation](../architecture.md#protocol-layers) and [coordination design direction](../coordination.md). Preserve C1–C3 as separately useful baseline work. These extensions are subsequent work beyond the initial sprint.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| C4.1 | open | C1.2, A1.1, A1.2 | `specs/communications/message-profile.md` | Specify bounded encoding, authenticated metadata, per-message profile binding, compatibility, unknown optional versus required fields, time units, clock assumptions and deadline boundaries. Include the old text case and delayed messages across versions. Check existing size and authentication bounds. |
| C4.2 | open | C4.1, C2.1 | `reference/communications/message.py` | Compose the message codec with the protected exchange. Validate structured messages after core commit and before display, response or action. Exercise ordinary text, optional fields, ambiguity and changed metadata. Preserve commit on semantic rejection and baseline acceptance and pad accounting. |
| C4.3 | open | C4.2 | `experiments/communications/coordination.py` | Model authenticated profile negotiation, independent response requests, recipient decisions and deadlines. Test loss, reordering, stale negotiation, mismatched replies, duplicate requests under fresh slots, interrupted action, restart, absent return paths and resource limits. |
| C4.4 | open | C4.3, C2.2 | `research/communications/coordination-results.md` | Compare baseline and negotiated workloads. Score timely delivery separately from expired display and action. Record acknowledgment semantics, clock assumptions, costs and metadata leakage. Identify evidence still needed for review. |

[All subprojects](../../ROADMAP.md) · [Contribution guide](../../CONTRIBUTING.md)
