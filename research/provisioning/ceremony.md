# E3.1 · Offline pairing and reissue

This is a contract for two operators meeting in person with disposable synthetic batches. The protected assets are both directions of unused material and the authority to use them. Assume a trusted offline provisioner, private direct loading links, honest local controls and displays, and protected history that survives reset and cannot be rolled back. A failed check costs the affected batch and can interrupt service until the next meeting. No hardware, entropy source, operator performance or erasure has been validated.

## Before either endpoint can use the batch

1. **Identify the pair.** Keep the relay disconnected and message input, output and acceptance disabled during pairing. Each operator recognizes the other in person and checks both device identities against an independently established offline inventory. Agree which specific device is A and which is B. Check trusted boot, debug lock and local custody per the [device boundary](../../hardware/design/data-flow.md). Refuse unknown or duplicate identities, unexpected devices, unverifiable lock state or uncertain history. A matching label supplied by the loader alone is insufficient.
2. **Reserve identities once.** Register a fresh opaque batch ID and a fresh public 16-byte context ID against one pair and session before staging. Check both endpoints and the offline issuance history for prior or concurrent use, including aborted and retired IDs. Reject collisions without overwriting old records. Block conflicting live bindings pending reconciliation. No alias, reset, backup or new name makes an old batch fresh.
3. **Stage privately.** Require a complete batch with an explicit source and conditioning release decision, usable length and no outstanding alarm. For a dummy run supply only a synthetic decision. The [health monitor](../entropy/health.md) counts raw candidates and can pass a predictable stream. It cannot authorize release. On alarm or acquisition interruption quarantine the whole staged batch, including unfinished material. Require explicit clearance, a new ID and fresh startup before another acquisition.
4. **Load both devices under observation.** Partition once as below. Transfer the same complete block and binding directly to each protected store. Check each stored slice byte for byte against its intended source inside the trusted loading boundary. Expose only pass or fail, never sample bytes, secret-derived check digits or partial dumps. A missing comparison fails the load. Keep both copies disabled. Account for all staging paths and clear temporary copies before release. No retained provisioner copy, removable spare, archive or relay access is permitted.
5. **Compare and release.** Read the binding from each trusted device, compare all shared fields to the agreed record, and check the local roles are complementary. Each operator confirms locally. Require both complete load checks, both confirmations, initialized protected state and both durable ready records before either device may enter service. Keep both devices in custody and the traffic path disabled through the final check of both activation records. If one record or outcome is missing, quarantine both. This rule assumes a trusted interlock against premature use, including across restart. A pair of independent writes alone cannot provide it.

## Binding and material accounting

The shared record fixes both device IDs in A/B order, session, batch, context, [v1 envelope](../../specs/communications/envelope.md), one immutable [profile](../../specs/communications/message-profile.md) for both directions, eligibility/expiry policy, total usable bytes and the following partition descriptors. Each direction has its own data length, authentication slot count and inbound attempt limit. Each device checks its assigned identity and role against the shared record. Compare against the expected layout even if both displays agree with each other.

For direction 0 (A sends to B), then 1 (B sends to A), take the declared data bytes followed by the declared number of [4,165-byte authentication slots](../authentication/reference-tags.md). Use nonnegative integer capacities within the reference limits. Reject overlap, gaps, overflow, truncation, surplus bytes or changed direction/purpose labels. The two copies match at each position. Different positions require independently supplied material across pools and batches. Disjoint addresses cannot establish independence.

| Direction | Purpose | Test block range in bytes | Local use |
| --- | --- | --- | --- |
| 0 | Data | [0,12) | A encrypts, B decrypts |
| 0 | Authentication | [12,8342) | A generates, B verifies |
| 1 | Data | [8342,8354) | B encrypts, A decrypts |
| 1 | Authentication | [8354,16684) | B generates, A verifies |

Each direction starts at data offset and sequence zero **relative to its own pools**. Set up one protected sender per direction with [exclusive first release](../lifecycle/live-results.md), and an independent [receiver](../../specs/authentication/acceptance.md) with empty spent records, room for all slots and its agreed verification budget. Never expose a reusable release permission. A receiver's matching copy confers no local permission to send in that direction. Network packets cannot change the binding, replenish a budget or grant activation.

## Custody after the meeting

The intended inventory is one protected copy at A and one at B. Each operator keeps their assigned device under local control. Keep issuance and retirement records offline with the custodians. Record the opaque IDs, roles, confirmations, copy dispositions and any refusal reason. Protect these linkable records. The provisioner retains only batch identity, usable lengths and health outcome. Do not log material or use an archive to restore a communication context.

- **Interrupted or mismatched handoff.** Disable and isolate all reachable copies, including partial loads. Mark the batch and context permanently ineligible in protected history. Record missing copies as unaccounted for. Never complete a partial load later, reclaim a suffix or reactivate a quarantined ID.
- **Loss or suspected exposure.** Stop affected use locally and notify the peer via an independently authenticated route. Retire every affected context on both sides, including both directions and any other batch on a lost device. Hold recovered devices out of service. A missing device cannot be remotely disabled by this procedure. Until notified, the peer may still act on traffic. Treat all material potentially retained by the missing device as exposed.
- **Renewal.** Recheck identities, resolve the incident and establish trust in any replacement before repeating the ceremony with entirely new material, batch and context. For routine refill, preserve an independently eligible older context's original profile, expiry, debits and spent state for delayed deliveries. Retirement ends acceptance permanently. A new context never inherits or resets the old one's authority.

A hidden third copy can leave all comparisons and inventory counts apparently correct. Whoever holds the copied data can read corresponding recorded or future traffic. Copied authentication material also undermines sender attribution. A clone with separate release state defeats the single-emitter assumption even if both legitimate ledgers are intact. Quarantine prevents further authorized use at informed endpoints. It cannot recall a copy, undo disclosure or demonstrate physical destruction.

## Paper checks for a dummy handoff

Start each independent case with two distinct inventory devices, session S1, unused batch P1, context `000102030405060708090a0b0c0d0e0f`, profile `text/1`, the table above and three attempts per receiver. Assume all other checks pass. Compare the [C2.3 fixture](../communications/interop.md) with `python3 -m reference.communications.interop` from the repository root. It exercises the partitioned exchange only.

| Change | Required outcome |
| --- | --- |
| None | Both ready, then both active. Each holds 2 × (12 + 2 × 4,165) = 16,684 bytes. Two copies occupy 33,368 bytes before metadata. |
| Exchange the two equal-sized data ranges, or label an authentication range as data | Refuse even though the total length still matches. Compare bytes at the intended coordinates and check each descriptor. |
| Both displays name a substitute B, or one shows `message/1` | Refuse against the inventory or profile agreement. |
| Interrupt after A loads or after only A records activation | No traffic. Quarantine P1 at both ends. A later matching display or a new context with P1 cannot revive it. |
| Lose B after activation, then recover it after reissue | Retire P1, require a fresh pair check and new material under P2 and a new context. The recovered P1 remains ineligible. |

These are expected decisions for [E3.3 and E3.2](../../docs/projects/entropy.md#e3--provision-and-replenish). Executable manifest validation, physical trials and [storage persistence](../../docs/projects/lifecycle.md#l3--separate-retirement-from-destruction) remain separate.
