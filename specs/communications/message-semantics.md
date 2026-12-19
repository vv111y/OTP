# C4.5 · Message validity and recipient policy, version 1

This is the interpretation of the declared fields in [C4.1](message-profile.md), not a new wire format, a clock implementation, a delivery guarantee or a profile-negotiation protocol. The pilot uses synthetic local clock inputs. The [coordination design](../../docs/coordination.md) distinguishes the sender's assertions from the recipient's decisions.

## Preserve the core boundary

Use the [A1.1 acceptance order](../authentication/acceptance.md) unchanged, including verification debit, atomic spent sequence and data interval before decryption, strict UTF-8, local context eligibility and replay refusal. At the [C2.1 handoff](../../research/communications/exchange.md) associate the accepted local Decision with the **actual** provisioned inbound context. Do not present the inherited `display` field before interpretation. For `text/1` the entire payload is ordinary text, even if it looks like C4.1 syntax. For `message/1`, validate the complete canonical representation and required fields before assessing validity. A missing mapping, invalid representation or unsupported required semantics is a refusal, not a time-unknown structured message and never a fallback to ordinary text.

Core context expiry is not a message deadline. It denies delivery under the core's rules regardless of the content's asserted time; no message can renew a context. A refusal before verification does not spend another attempt, one after debit retains that debit, and one after commit retains both spent entries. A message-layer refusal after commit also retains both spent entries and the verification debit. No packet-specific display, sender label, response or action follows refusal. Expired or time-unknown content can instead be successfully interpreted and displayed with its status as specified below; it is not a replay or a semantic refusal. Retransmission remains byte-identical; editing metadata consumes a fresh allocation and does not undo an earlier decision.

The original context-to-profile mapping controls interpretation of delayed frames, not the current preferred profile. The old context must still be eligible under A1.1; retirement, expiry or a spent record prevents delivery.

## Assertions and local clock evidence

All timestamps are optional sender assertions in C4.1's uint64 whole-second scale. Creation time (field 2) describes creation of the content; send time (field 3) describes its release. Retransmitting saved bytes does not update either. Expiration (field 4) describes the last time the sender considers the content within its declared validity; equality is still within validity. An absent field 4 means **no declared expiry**, not timestamp zero, infinity, unknown clock or permanent authority to act. A new frame may carry historical content already expired at its claimed send time.

Even an authenticated assertion from the locally bound peer does not prove a clock accurate, a message sent at that time or an instruction truthful. The recipient must have independent, locally trusted evidence of the relationship between its present time and the sender's asserted time scale, including uncertainty. A relay timestamp, cleartext header, plausible numerical value, or sender timestamp by itself cannot establish this relationship. In the synthetic pilot the local caller supplies either an inclusive interval `[lo, hi]` containing the possible present time on that agreed scale, or no trusted interval. The caller attests that the local reading, relationship to the sender's scale and uncertainty are usable for **this decision instant**. There is no algorithm for establishing that trust in this task. Missing relationship, unknown sender clock reliability, expired calibration, lost trusted clock state after restart or observed time rollback must give no trusted interval until independently re-established. An observed delay from the test harness is not a production clock input.

For example, if the local clock reading is `r`, a locally justified sender-minus-recipient offset interval is `[d_min,d_max]` and the reading and conversion have a worst-case additional uncertainty of `u >= 0` seconds, then use `[r+d_min-u, r+d_max+u]`. Include drift since calibration, processing delay up to the decision and quantization in conservative bounds; round a nonintegral lower bound down and upper bound up. Do not estimate an offset from the asserted creation or send time. This example explains the caller's assumptions, not a requirement that the implementation obtain these quantities automatically.

The interval supplied to interpretation is usable only when both endpoints are integers (not Booleans), `0 <= lo <= hi <= 2^64-1`, and local trust is established. Compute signed offsets and sums without wrap or truncation. Out-of-range, inverted or absent endpoints are unusable; do not clamp them to the timestamp range or choose a point estimate. An uncertain/unusable local interval is not by itself an invalid message. Do not compare clock readings in two different domains without the bound that relates them.

Creation and send times never narrow the trusted interval or initialize a clock. If both are present but creation is greater than send, their asserted chronology is inconsistent. If the trusted interval exists but an asserted creation or send time exceeds its upper endpoint, the asserted event is wholly in the future relative to this reception/decision, also inconsistent. This uses the pilot's assumption that the content has been created and the frame has been emitted before its acceptance. Equality is allowed; a time within the uncertainty interval is not wholly in the future. Neither expiry nor a response deadline is an event asserted to have already happened; a deadline preceding send or creation is not itself a malformed assertion.

Treat an inconsistent creation/send assertion as a separate warning and veto on time-dependent action: do not infer its age, and do not claim that the actual sender acted dishonestly. Assess declared expiry using the full independent trusted interval, not by amending it from the inconsistent assertion. If the conflict means the relationship to the sender's time scale truly cannot be trusted, the local caller must supply no usable interval. When chronology is not contradicted it remains an assertion, not independently established fact. If no usable interval exists there is no measured age; neither a missing send/creation field nor an assertion that falls within a bound proves timely generation or delivery.

## Classify a declared deadline

Use the following ordered rule independently for expiration and for a requested response deadline if present. This is applied only to a successfully interpreted structured payload.

1. If the deadline is absent, return `no-declared-deadline` (shown as `no-declared-expiry` for field 4).
2. If the local time interval is unusable as above, return `time-unknown`.
3. For a usable inclusive interval and deadline `E`, compare directly:
   - `hi <= E`: `within-validity`.
   - `lo > E`: `expired`.
   - otherwise (`lo <= E < hi`): `time-unknown`.

These three cases partition usable intervals. Do not test the midpoint, subtract unsigned timestamps or compute `E+1` (which can overflow). Do not equate the receipt/verification instant with later action unless the clock bound covers that instant. The synchronous synthetic C4.2 trial may use one interval for its immediate local interpretation and modeled action decision; in a delayed action the recipient must reassess with a trusted interval for that action instant and context eligibility, without reaccepting the frame or resetting the spent record. A previously within-validity status does not authorize indefinite later use.

## Presentation and action

The pilot's local policy is explicit:

| Result after core and profile selection | Presentation | Time-dependent automation eligibility |
| --- | --- | --- |
| Ordinary `text/1` | Original text and locally bound peer, unchanged; no invented validity label | None; no structured instruction |
| Structured `no-declared-expiry` | Content, peer, label that the sender declared no expiry, and any inconsistent-time warning | No time-dependent action authorized by these fields |
| Structured `within-validity` | Content and declared expiry with within-validity label and any inconsistent-time warning | Eligible for consideration only without inconsistent assertions, **not** authority; a separate affirmative pre-agreed local action policy is required |
| Structured `expired` | Historical content with expired label, declared expiry and any inconsistent-time warning clearly distinguishable from the content | Block time-dependent action |
| Structured `time-unknown` | Content with explicit validity-unknown warning, asserted expiry and any inconsistent-time warning, not a within-validity label | Block time-dependent action |
| Core or profile refusal | No packet-specific presentation | No action or response |

Thus the testable pilot predicate for a time-dependent action is an accepted, successfully decoded structured message, a within-validity assessment at the action instant, no inconsistent time assertions, and affirmative local policy permitting that specific action while the context remains eligible. The default is no automated action. No syntactically valid message authorizes itself. Historical presentation is chosen here so the recipient retains information; an operator can still decline or suppress it under a separate local policy. It is not a stale-display success in the original emergency workload. Labels and warnings are local presentation state, not outward acknowledgments or proof of actual execution.

A C4.1 response request (field 5) is optional: device acceptance, recipient acknowledgment or substantive response. Device acceptance is distinct from comprehension, agreement or execution. A request with no deadline establishes none; a deadline, if present, is evaluated on its own using the same rule, independently of the message expiry. An expired requested response deadline does not make an otherwise valid message expired, and a within-validity response deadline does not restore expired content. These are interpretations for local information only; this pilot emits no automatic response, and neither field activates a new profile, negotiates a policy or authorizes an action. The recipient may decline, and any future permitted response is a new authenticated message in the return direction using its own fresh pad and slot and explicit reference to the intended message. A reference asserts a target under C4.1; response matching, challenge-response, explicit agreement, pending requests, timeouts and durable negotiation/workflow state are C4.3, not implicit in this format. In particular absence of a response by a stated deadline may leave an overdue or unknown request; it does not prove nonreceipt, comprehension, compliance, failure or any specific cause.

## Synthetic decision table

Here `C,S,E` are optional creation, send and expiry fields, `—` denotes absence, and `?` denotes no usable trusted interval. Assume the core accepted and the payload is canonical unless otherwise stated. An "eligible" action still requires the local affirmative policy, assumed disabled except in the C4.2 action-decision witness. The numbers are test times on the declared scale, not measured clocks.

| Context / assertion case | C,S,E | Trusted interval | Validity label / output | Action eligibility |
| --- | --- | --- | --- | --- |
| Ordinary text (even if prefix-looking) | — | ? | Literal ordinary text | None |
| Delayed prior eligible `text/1`, same content now resembles structured format | — | [91,91] | Literal ordinary text, old binding | None |
| Structured, no expiry | 0,0,— | ? | No declared expiry | No |
| Structured, expiry with no local relationship | 0,0,90 | ? | Time-unknown | No |
| Structured, bound wholly before expiry | 0,0,90 | [88,89] | Within validity | Eligible |
| Structured, bound ending on expiry | 0,0,90 | [89,90] | Within validity | Eligible |
| Structured, exact deadline | 0,0,90 | [90,90] | Within validity | Eligible |
| Structured, late by one second | 0,0,90 | [91,91] | Expired, historical | No |
| Structured, straddles deadline | 0,0,90 | [90,91] | Time-unknown | No |
| Structured, historical when sent | 0,91,90 | [92,92] | Expired, historical | No |
| Structured, inconsistent creation after send | 2,1,90 | [80,80] | Within validity by declared expiry, inconsistent warning | No |
| Structured, asserted send wholly future | 0,100,90 | [89,90] | Within validity by declared expiry, inconsistent warning | No |
| Structured, conflict leaves local clock relationship unusable | 2,1,90 | ? | Time-unknown, inconsistent warning | No |
| Structured, asserted send within uncertainty | 0,90,90 | [89,90] | Within validity (no proof of age) | Eligible |
| Structured, no expiry but inconsistent times | 2,1,— | [80,80] | No declared expiry, inconsistent warning | No |
| Structured, timestamp zero is explicit | —,—,0 | [0,0] | Within validity | Eligible |
| Structured, expiry at maximum uint64 M | —,—,M | [M-1,M] | Within validity | Eligible |
| Structured, out-of-range interval | —,—,M | [M,M+1] | Time-unknown | No |
| Unchanged delayed prior context now expired in core | any | any | Refusal, no output | No |
| Authenticated unknown required metadata / malformed structured representation | any | any | Refusal, no output | No |

For response-deadline cases, at interval [90,90] with expiry 90 and response deadline 89, label message within validity and requested response deadline expired. With expiry 89 and response deadline 90, label message expired and requested response deadline within validity; this does not authorize action on the content. An absent response request remains absent, with no deadline or acknowledgment implied (C4.1 already refuses field 6 without field 5).

Reproduce the [interval/table arithmetic witness](../../tests/test_message_semantics_spec.py) with:

```sh
python3 -m unittest discover -s tests -p test_message_semantics_spec.py -v
```

It checks the inclusive classifier against exhaustive small integer-time intervals, boundary table cases and conservative input limits, with no parser, trusted clock or protected integration. C4.2 must exercise the actual decoder and handoff, including semantic refusals that leave prior core commits/debits intact, delayed/profile cases and modeled action decisions with a positive local-policy control.

The [H1.2 90/91-second failure](../../research/endpoints/decisions.md#first-delivery-can-already-be-late) and [C2.2 matched relay trial](../../research/communications/relay.md) remain baseline results: both active v1 trials display the same first alert, but arrival/display at 91 seconds is one miss and one stale display (90 is on time). An opt-in structured alert with asserted expiry 90, trusted exact decision times, and the pilot policy above could label the 91-second case expired and withhold time-dependent action. It still missed the deadline; historical display still scores stale under the original zero-stale policy. With no reliable clock relation even that label becomes time-unknown. No local interpretation can undo relay delay, prove actual freshness, or establish that any participant responded. C4.5 specifies decisions only; there are no measured clocks, live alerts or operational authorization.
