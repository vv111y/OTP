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
| C3.1 | open | C2.3, B2.2, C3.4, C4.6 | `experiments/communications/files.py` | Implement the reviewed binary-over-text profile for arbitrary synthetic byte files, including empty, short and multichunk inputs. Reassemble missing, repeated and reordered chunks; check bounded whole-file completeness, cancellation, noncanonical encoding refusal and exact pad/attempt accounting with actual reference tags. Stop at file transport; do not change v1 framing or claim durable storage. |
| C3.2 | open | C3.1, C3.5 | `experiments/communications/media.py` | Replay the B2.2 voice and video traces through the common C3.5 trace harness; implement video packetization/trace comparison. Measure deadline misses, pad depletion, jitter and failure under loss for both profiles, with identical accounting rules. Report simulation limits; no live media or QoS claim. |
| C3.3 | open | C2.3, E3.1, C3.6 | `research/communications/groups.md` | Compare the C3.6 pairwise baseline with one proposed small-group scheme on the same workload. Trace a join and departure, material replacement and limits of shared-key sender attribution. Include a stale member and a failure of attribution; no new group-crypto implementation. |
| C3.4 | open | C2.3, B2.2 | `specs/communications/binary-profile.md` | Specify canonical binary-over-strict-UTF-8 (base64) inside a newly provisioned context/profile, never rebinding an existing text or structured context: finite chunk identity, length, count and cancellation semantics; compute maximum useful bytes and exact encoded lengths. Specify negative/compatibility vectors, including ordinary text resembling encoded data and attempted context remapping; binary decode stays in the trusted receiver after core commit. Contrast a separate envelope without implementing it. Require separate interface review; if the bounded profile cannot meet the contract, stop for design decision rather than changing v1. |
| C3.5 | open | C3.1, B2.2 | `experiments/communications/media_voice.py` | Build a reusable bounded packet-trace replay and the named B2.2 voice workload using the C3.1 profile accounting. Use deterministic timestamp/loss/reorder traces, report per-direction deadline, jitter, depletion and drop counters; verify no-loss and over-budget controls. Do not implement video or claim real network measurements. |
| C3.6 | open | C2.3, E3.1, B2.1 | `experiments/communications/pairwise_groups.py` | Implement pairwise fan-out accounting under fixed independent directional/purpose pools. Use a named B2.1 group workload and parameterized membership; check join, departure, replacement, exhaustion, unavailable peer and exact counts against hand calculations. Deliver baseline only; no group-shared key claim. |

## C4 · Extend message and coordination profiles

Build on the [layer separation](../architecture.md#protocol-layers) and [coordination design direction](../coordination.md). Preserve C1–C3 as separately useful baseline work. These extensions are subsequent work beyond the initial sprint.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| C4.1 | done | C1.2, A1.1, A1.2 | [Message profile](../../specs/communications/message-profile.md) | Specify bounded unique encoding inside the encrypted payload, authenticated per-message profile binding via a locally provisioned context-to-profile mapping for this pilot, version/extension grammar, unknown optional versus required fields and time representation/units. Give valid, malformed and ordinary-text ambiguity examples; check v1 size and A1.2 authentication bounds without changing the outer envelope. Keep clock interpretation, expiry and delayed-message policy in C4.5. |
| C4.5 | done | C4.1 | [Message semantics](../../specs/communications/message-semantics.md) | Specify sender creation/send assertions, absent expiry, clock uncertainty and recipient display/action policy. For the pilot, classify a message as within validity when the entire stated uncertainty interval is at or before the expiry, expired when entirely after it, otherwise time-unknown. Distinguish no declared expiry and core context expiry from a time-unknown assertion. Tabulate ordinary text, delayed prior profile, valid, expired and time-unknown cases including uncertainty spanning the deadline. Distinguish response request semantics from negotiation (C4.3); do not change core commit or wire format. |
| C4.6 | open | C2.3, C4.2 | `reference/communications/structured_interop.py` | Compose actual reference tags with the C4.2 structured decoder in trusted child-process endpoints before presentation. Demonstrate with executable controls that core-rejected frames never reach decoding, genuine malformed/expired/uncertain protected content retains debit/spend and blocks action as specified, and delayed prior context retains its profile. Match bidirectional text vectors and material accounting; authentic malformed payload and altered tag must take distinct paths. No real durability or clock claim. |
| C4.7 | open | C4.6 | `experiments/communications/negotiation.py` | Model explicit mutually authenticated agreement for locally provisioned profile contexts with unique exchange IDs; no silent downgrade or remap. Exercise simultaneous, lost, reordered, stale and unsupported proposals, restart and rollback refusal, while delayed prior-profile messages remain literal. Use an explicit input contract with separate interface review; do not change the core or implement request/action policy. |
| C4.8 | open | C4.6 | `experiments/communications/requests.py` | Under a fixed authenticated profile model independent response requests, types and references bound to context/direction. Check matching, mismatched, late and missing replies, absent return path, nonrecursive bounded responses and fresh return allocation; silence is unknown, not proof of receipt or nonreceipt. Exclude negotiation and external side effects; deliver tested reusable request state machine. |
| C4.2 | done | C4.1, C4.5, C2.1 | [Message codec and adapter](../../reference/communications/message.py) and [evidence](../../research/communications/message.md) | Compose the message codec with the protected exchange. Validate structured messages after core commit and before display, response or action. Exercise ordinary text, optional fields, ambiguity, changed metadata, delayed prior profile and unknown required semantics. Test C4.5 expired and uncertain-time decisions before action. Preserve spent records and attempt debit on semantic rejection, with no presentation or action for rejected semantics; retain baseline acceptance and pad accounting. |
| C4.3 | open | C4.2, C4.6, C4.7, C4.8 | `experiments/communications/coordination.py` | Compose C4.7 negotiation and C4.8 response requests with recipient decisions, deadlines and action models. Reassess validity and local clock uncertainty at the actual delayed action instant; no time-dependent action if expired, unknown or context retired. Test loss, reordering, stale negotiation or rolled-back mapping, mismatched replies, duplicate logical requests under fresh slots, interrupted action, restart, absent return paths and resource limits. Demonstrate uncertainty after a side effect but before outcome commit; no exactly-once claim. Keep core replay/spend/debit unchanged; no new wire protocol or external action. |
| C4.4 | open | C4.3, C2.2 | `research/communications/coordination-results.md` | Compare baseline and negotiated workloads. Score timely delivery separately from expired display and action. Record acknowledgment semantics, clock assumptions, costs and metadata leakage. Identify evidence still needed for review. |

[All subprojects](../../ROADMAP.md) · [Contribution guide](../../CONTRIBUTING.md)
