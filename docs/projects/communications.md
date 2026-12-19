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
| C2.1 | done | C1.2, L2.3, A2.2 | [Synthetic exchange](../../reference/communications/exchange.py) and [evidence](../../research/communications/exchange.md) | First implement a synthetic XOR sender with disjoint data and authentication allocations and immutable retransmission. Then integrate the v1 codec and symbolic receiver including verified commit before strict UTF-8 display; identify the post-commit/pre-presentation interface and test no premature presentation. Check independently fixed known-answer bytes, both directions, lost response or abandoned allocation, retry and exhaustion; relay receives only opaque frames. No real authentication. |
| C2.2 | done | C2.1, B2.1 | [Relay experiment](../../experiments/communications/relay.py) and [evidence](../../research/communications/relay.md) | Delay, drop, duplicate and reorder envelopes. Compare bytes, timing and delivery observations for text and a stale emergency alert. Record what the relay can infer. |
| C2.3 | done | C2.2, A3.2 | [Two-process reference-tag exchange](../../reference/communications/interop.py) and [transcript](../../research/communications/interop.md) | Run two separate processes using the reference tag generator and verifier. Exchange encoded bytes and check exact accepted output, altered frames and replay refusals. Publish a reproducible transcript. |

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
| C4.1 | done | C1.2, A1.1, A1.2 | [Message profile](../../specs/communications/message-profile.md) | Specify bounded unique encoding inside the encrypted payload, authenticated per-message profile binding via a locally provisioned context-to-profile mapping for this pilot, version/extension grammar, unknown optional versus required fields and time representation/units. Give valid, malformed and ordinary-text ambiguity examples; check v1 size and A1.2 authentication bounds without changing the outer envelope. Keep clock interpretation, expiry and delayed-message policy in C4.5. |
| C4.5 | done | C4.1 | [Message semantics](../../specs/communications/message-semantics.md) | Specify sender creation/send assertions, absent expiry, clock uncertainty and recipient display/action policy. For the pilot, classify a message as within validity when the entire stated uncertainty interval is at or before the expiry, expired when entirely after it, otherwise time-unknown. Distinguish no declared expiry and core context expiry from a time-unknown assertion. Tabulate ordinary text, delayed prior profile, valid, expired and time-unknown cases including uncertainty spanning the deadline. Distinguish response request semantics from negotiation (C4.3); do not change core commit or wire format. |
| C4.2 | done | C4.1, C4.5, C2.1 | [Message codec and adapter](../../reference/communications/message.py) and [evidence](../../research/communications/message.md) | Compose the message codec with the protected exchange. Validate structured messages after core commit and before display, response or action. Exercise ordinary text, optional fields, ambiguity, changed metadata, delayed prior profile and unknown required semantics. Test C4.5 expired and uncertain-time decisions before action. Preserve spent records and attempt debit on semantic rejection, with no presentation or action for rejected semantics; retain baseline acceptance and pad accounting. |
| C4.3 | open | C4.2 | `experiments/communications/coordination.py` | Model authenticated profile negotiation, independent response requests, recipient decisions and deadlines. Test loss, reordering, stale negotiation, mismatched replies, duplicate requests under fresh slots, interrupted action, restart, absent return paths and resource limits. |
| C4.4 | open | C4.3, C2.2 | `research/communications/coordination-results.md` | Compare baseline and negotiated workloads. Score timely delivery separately from expired display and action. Record acknowledgment semantics, clock assumptions, costs and metadata leakage. Identify evidence still needed for review. |

[All subprojects](../../ROADMAP.md) · [Contribution guide](../../CONTRIBUTING.md)
