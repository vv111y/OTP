# Proposed system and component interfaces

The first communications trial has two people, two trusted devices and an untrusted relay path. The participants can meet before messages exist. The same research programme also studies other workloads and independent key custody. The diagram describes a design to test. No hardware has been validated.

```mermaid
flowchart TD
    S["Physical entropy and health tests"] --> P["Offline provisioning"]
    P -->|"Paired material"| A["Device A with local input and display"]
    P -->|"Paired material"| B["Device B with local input and display"]
    A -->|"Opaque frame"| T["Phone, computer or store-and-forward service"]
    T -->|"Untrusted input"| B
    B -->|"Separate return material"| T
    T -->|"Untrusted input"| A
```

The independent ledger in [experiment 01](01-allocation.md) represents a property needed at one sender. It is neither a proposed central server nor evidence that an offline board can supply that property. The receiver needs independent acceptance state. A cloned receiver could display an old instruction even when every sender reservation was unique.

## A message across the boundaries

| Boundary | What crosses it | Failure to demonstrate |
| --- | --- | --- |
| Entropy → provisioning | A measured batch, extraction assumptions and usable length | An unhealthy source produces a batch that should have been quarantined |
| Provisioning → local custody | Paired, disjoint allocations by correspondent, direction and purpose | Renaming, swapping or restoring material makes a used range appear new |
| Application → allocator | A request for new protected bytes or a request to retransmit a saved frame | A retry performs new encryption on an existing interval |
| Allocator → protected output | A one-use reservation and a definite outcome or an uncertain outcome | A live clone releases two different messages using the same reservation |
| Trusted device → relay | Opaque bytes and documented public metadata | A marker placed in local plaintext reaches a host log or assistant |
| Relay → receiver | A bounded, untrusted packet | A malformed packet changes persistent state or consumes arbitrary future material |
| Receiver → display | Authenticated text for a previously unused sequence and range, with its locally bound peer. The [age is unknown](../research/endpoints/decisions.md#first-delivery-can-already-be-late). | A delayed first delivery misses its deadline, a replay appears after restart, or a failed check releases plaintext |

A public header is not automatically trustworthy. Unauthenticated lengths need safe parsing limits. Acceptance depends on the authenticated context, replay policy and durable state. Assuming that saving the state and displaying a message are a single operation would hide an important failure boundary.

## Protocol layers

| Layer | Owns | Interface to the next layer |
| --- | --- | --- |
| Cryptographic and pad lifecycle | Bounded framing, secrecy and integrity, peer and context binding, unique use, replay checks, verification budget and context eligibility | Verified and committed payload associated with a local peer and context |
| Message | Versioned format, optional authenticated metadata, content and interpretation | Parsed message with declared meaning and explicit unsupported or unknown fields |
| Coordination | Participant policies for validity, responses, challenges, deadlines, workflow and action | Decisions, notifications and optional new messages |

The [v1 text frame](../specs/communications/envelope.md) is the baseline. Keep its existing byte layout, tests and acceptance order. A later message profile may use structured UTF-8 inside its protected payload, for example, if the profile is explicitly agreed before interpretation. Ordinary text must remain ordinary text even when it resembles structured metadata. A change to the outer framing or authenticated input would need separate compatibility and authentication analysis.

Separate cryptographic context expiry from the sender's intended message expiry. A replay, invalid tag, expired pairing or uncertain protected state is handled by the core. A genuine, first-delivered message may describe an event that has already ended. Whether to retain, display with a warning, dismiss or act on it belongs to the negotiated application policy and the recipient.

See [message and coordination profiles](coordination.md) for requirements and the C4 work plan in the [communications subproject](projects/communications.md#c4--extend-message-and-coordination-profiles).

## Keep components independently testable

- **Software.** Communicate through documented inputs, outcomes and synthetic vectors. A symbolic verifier can test state transitions. Only a separately reviewed construction can support a cryptographic claim.
- **Hardware.** Identify what a power loss, snapshot, physical probe or malicious update can copy or roll back. Record the trust placed in firmware, boot code, debug ports, input, display and physical storage.
- **Operations.** Record the data and authentication pools separately. Count rejected attempts, discarded reservations, cover traffic, delivery failures and human work. Use the same workload and success threshold for alternatives.
- **Custody.** Archive recovery is a separate design. A successful disaster-recovery drill must not restore a communication pad, receiver replay state or a stale sender permission.

When an interface changes, identify the producing and consuming tasks, add a versioned example of the new behaviour and retain a failing example of the old assumption. See the [subproject tables](../ROADMAP.md).
