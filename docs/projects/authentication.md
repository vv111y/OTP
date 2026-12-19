# A · Authentication, integrity and delivery

What may the recipient trust when a message arrives? Evaluate information-theoretic authentication, including Wegman–Carter families, and the separate receiver state necessary for freshness.

**Boundary.** Own message acceptance, verification limits and the response to loss, replay and desynchronization. The communications team owns byte encoding. Use disposable vectors and clearly identify any computational assumptions.

## A1 · Specify the acceptance rule

The same packet and receiver state must lead to a defined decision, including at budget exhaustion.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| A1.1 | done | F1.2 | [Receiver decisions](../../specs/authentication/acceptance.md) | List all fields that require binding, their purpose and the action on failure. Walk through a valid packet, altered direction, expired context and replay. Specify what can be displayed. |
| A1.2 | done | A1.1 | [Lifetime forgery budget](../../research/authentication/bounds.md) | Choose a published construction for review. State its assumptions, independent secret pools, attempt and message-size bounds, lifetime error and exhaustion policy. Include failures and verification feedback. |

## A2 · Model verification and replay

A synthetic receiver can reject replays and expired contexts while retaining valid out-of-order messages. An [unseen alert can already be too old](../../research/endpoints/decisions.md#first-delivery-can-already-be-late).

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| A2.1 | done | A1.2, C1.2 | [Symbolic receiver](../../experiments/authentication/receiver.py) | Use a symbolic verifier. Model reorder, gaps, duplicate packets, invalid tags and an exhausted verification budget. Show the expected display decision for each. |
| A2.2 | done | A2.1, L2.3 | [Restart model](../../experiments/authentication/restart.py) and [evidence](../../research/authentication/restart.md) | First exhibit stale replay acceptance and restored attempt budget under rollback. Then compare surviving debit and atomic spent records with uncertain-state refusal. Inject before debit, after debit before verification, after verification before commit, after commit before display and after display. Test invalid and interrupted checks, lost display and replay; retain debit without spending arbitrary data on unauthenticated input. Model only; no physical durability claim. |

## A3 · Check a reference implementation

A second reader can reproduce the tag calculations and assess the stated bound.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| A3.1 | done | A2.2, F3.1 | [Frozen vectors](../../reference/authentication/vectors.json) and [evidence](../../research/authentication/vectors.md) | Publish synthetic positive and negative vectors using A1.2 parameters and bit order, with independently checkable intermediate values. Include one-byte and 4096-byte valid ciphertexts, empty-input structural refusal and a changed header; do not change v1 limits. |
| A3.2 | done | A3.1 | [Reference tags](../../reference/authentication/tags.py) and [receiver witness](../../research/authentication/reference-tags.md) | Generate and verify tags over A3.1 vectors with an independent calculation. Reject altered authenticated fields and test independent directional, context and purpose domains. Use a receiver integration witness for pre-verification release, not a tag-only test. No operational security claim. |

[All subprojects](../../ROADMAP.md) · [Contribution guide](../../CONTRIBUTING.md)
