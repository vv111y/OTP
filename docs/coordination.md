# Message and coordination profiles

This is a design direction for later experiments (C4). No metadata codec, negotiation mechanism, trusted clock or delivery guarantee has been implemented. The [v1 envelope](../specs/communications/envelope.md) and [acceptance policy](../specs/authentication/acceptance.md) remain the baseline.

## Optional message information

| Information | Interpretation |
| --- | --- |
| Creation or send time | The sender's assertion about when content was created or released. Distinguish those events. |
| Expiration | When the sender considers the content no longer applicable. Absence means no expiry declared by the sender. |
| Response requested and optional deadline | A request for an explicitly defined kind of response and when one is expected. |
| Message or request reference | Bind a response, update or challenge to the original message and its context, direction and negotiated profile. |
| Profile and version | Identify how to interpret the content and metadata. |

Authenticate all semantic fields. Prefer including them inside the encrypted payload to avoid directly disclosing intent, urgency or response requests to the relay. The outer header and traffic observations remain public as documented. Metadata may be revised by sending a new authenticated message referencing the earlier one. Only a saved frame can be retransmitted unchanged without another allocation.

For a structured profile, the trusted core passes the verified and durably committed payload to the message decoder before any display, response or action. A semantic rejection leaves the core's spent sequence and interval and verification debit intact. A decoder must bound the work it performs and suppress message-specific output on rejection. The ordinary v1 text path remains unchanged.

Authenticated times establish an assertion by the bound peer under the core's assumptions. They do not establish clock accuracy or third-party proof of authorship. The receiver needs a stated clock relationship and uncertainty bound to classify a message as within or outside a declared validity period. Report unknown when either time is unreliable or the uncertainty spans the deadline. An expired message can still convey useful historical information. Keep its content and expiry status distinguishable when presented. Automated actions require a locally agreed policy for stale or time-uncertain instructions.

## Coordination between actors

An ordinary asynchronous exchange requires no synchronized message clocks, return path or acknowledgment beyond the agreed provisioning and context policy. Actors may opt into a profile for collaboration, machine coordination or alerts. The message carries the information, and the coordination policy interprets it.

Distinguish device acceptance, explicit recipient acknowledgment and a substantive response. A receipt does not prove comprehension or execution. Requesting any of these is optional. A response must refer to the intended request, including its profile and meaning, and be authenticated in the return direction. Bind any challenge and response to the exchange, and reject stale or substituted responses. A challenge requires a return path and gives evidence of participation under stated assumptions, with no general guarantee of delivery time.

If a requested response is absent by its deadline, record an overdue or unknown outcome. Loss, delay, a refusal to respond, exhaustion and device failure can produce that observation. Do not infer receipt, nonreceipt, compliance or an identified cause from silence. A reply uses its own fresh data and authentication material. Opt-in automatic responses must obey local policy, bounded budgets and consent, with no recursion into an unbounded acknowledgment exchange. Refused or unverifiable frames still produce no packet-specific reply.

A new authentic frame can repeat an earlier instruction under a fresh sequence. A crash can also interrupt processing between durable core acceptance and application action. Specify how a workflow recognizes repeated requests, records outcomes and handles an uncertain action. Core replay rejection alone gives no exactly-once action guarantee.

## Evolution and negotiation

Start from a known, locally provisioned profile. Select interpretation for each message using an authenticated profile binding, for example a locally provisioned context mapping or an authenticated discriminator whose meaning has already been agreed. A delayed message must retain its original interpretation even after a change of policy. Specify unambiguous, bounded encoding, version and extension semantics. An explicitly ignorable optional field can be skipped. Unsupported required semantics, ambiguity or an unknown profile must prevent actions requiring that interpretation. Never infer a new profile from text that happens to resemble its syntax.

Bind proposals and agreement to the authenticated peer association, proposed profile and version, and a unique negotiation exchange. Require explicit agreement to activate new semantics. Describe how both parties handle delayed messages, lost or reordered negotiation messages, concurrent proposals and restart. Protect agreed state against rollback. Keep the old interpretation available for its own in-flight messages according to local policy. Silence, unsupported fields or an unauthenticated claim must not silently authorize a transition or weaker security. Coordination must never replenish the core's budgets, reset spent records, change key purposes or relax its checks.

## What to compare

Retain the ordinary v1 workload and the [late first-delivery counterexample](../research/endpoints/decisions.md#first-delivery-can-already-be-late). For the opt-in profile, compare unconditional display, labeled historical display and authorization to act. A late alert still counts as a missed deadline even when correctly labeled and safely withheld from action. The original emergency profile permits zero stale displays and zero misses. Keep that result as a baseline, and declare any new profile's display, action and timing metrics before testing.

Exercise no metadata and no response requested, valid and expired assertions, uncertain clocks, changed metadata, incompatible profiles, authenticated updates, unanswered requests, replayed or mismatched responses and interrupted negotiations. Account for metadata bytes, return traffic, consumed slots, verification attempts, persistent coordination state and leakage through observable size, timing and response patterns. Compare results under both a working relay and deliberate delay or loss. Timely delivery remains conditional on the communication setting.
