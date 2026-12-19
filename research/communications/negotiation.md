# C4.7 · Consent to select a provisioned context

[Local model](../../experiments/communications/negotiation.py) · [Controls](../../tests/test_negotiation.py) · [Profile binding](../../specs/communications/message-profile.md#profile-binding)

Run `python3 -m unittest discover -s tests -p test_negotiation.py -v` at the repository root.

## Trusted input contract

- Instantiate one serialized endpoint for each role A and B with the same unique 16-byte association, an initial context and a finite list of distinct 16-byte context IDs and profiles. These are already paired, authorized and backed by disjoint pools under [E3.1](../provisioning/ceremony.md). The association binds the two identities, roles and provisioning session. Never reinitialize it to recover state.
- A trusted local decision authorizes a particular target or complete proposal using `consent=True`. Control delivery supplies `authenticated_peer` from a separate trusted verifier covering the event type, direction, full association, initiator, uint64 serial, prior context, target and profile/version. An agreement includes the exact proposal. The peer argument represents that attestation, never a sender name taken from the event. A missing attestation fails. The model cannot detect a caller fabricating a valid one. It defines no wire format, authentication implementation or control-channel cost.
- The preferred ID selects new traffic. `profile_for` is a local consistency check on the **actual** still-eligible context of a committed delivery. A caller must suppress presentation on refusal or a mismatch with the bound decoder. The [C4.6 receiver](structured-interop.md) owns decoding. No payload sniffing, context remapping, budget change or revival of a retired context is possible through these model outputs. Core eligibility remains independently mandatory.

## State transitions

1. `propose` saves one outstanding offer before return. Its unique ID combines association, initiating role and increasing serial, never wrapping. A change requires a previously unselected context. This model disallows moving from `message/1` to `text/1` even with a fresh ID.
2. `agree` needs matching current source, provisioned target and version, fresh peer serial and explicit approval. It saves the agreement and selects the target locally. For concurrent offers A retains priority. B abandons its own pending offer only upon explicitly approving A's. Refusal changes nothing.
3. `confirm` requires a verified peer agreement matching the complete outstanding offer. The initiator then selects the target. Both parties preserve prior bindings. No timeout selects a fallback. Loss of the offer leaves both preferences unchanged. Loss of the agreement can leave the responder ahead. The initiator then refuses the new context and out-of-order proposals from it. Saved `pending` and `receipt` events allow explicit redelivery. No atomic switch, guaranteed progress, cancellation or deadline is assumed.
4. Restart requires the latest checkpoint including selection history, serials, pending offer and saved agreement. A missing or stale checkpoint halts use until exact restoration. The immutable provisioning table and a separate latest-state witness are assumed to survive intact. Rolling back both witness and state is outside the experiment. No persistent storage or clone protection is demonstrated.

The controls reorder a second proposal ahead of the first agreement, then recover and select a third context. A receipt naming another provisioned target with the same profile fails. An actual delayed child-process record carrying structured-looking ordinary text remains literal after agreement, while the new context decodes the same syntax. Request matching and action decisions remain separate.
