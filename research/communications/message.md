# C4.2 · Structured messages at the committed exchange boundary

The [reference adapter](../../reference/communications/message.py) implements the existing [C4.1 grammar](../../specs/communications/message-profile.md) and [C4.5 interpretation](../../specs/communications/message-semantics.md) with the C2.1 in-process synthetic protected exchange. The underlying envelope, receiver, allocation and tag oracle are unchanged. There is no actual tag generation in this path, no real clock, durable store, real-time transport or authorization to perform an action.

## Reusable interface

- `encode_message(tuple[Field, ...])` validates a complete sorted field collection and produces its canonical bytes. `decode_message(bytes)` validates the entire bounded grammar and returns its immutable field collection; validated unknown optional fields remain available for exact round-trip at the codec level, but have no local application semantics. The supported sender rejects unknown required fields, invalid values and oversized messages **before allocation**. `Field` holds an ID, `!`/`?` flag and exact text value. No implicit normalization or nested parsing. Both byte and field limits are checked; field headers are scanned only within the 13-byte bound, header integers are size-checked, and values are consumed by byte count.
- `provision(tuple[Context, ...], material)` supplies both endpoints for each locally agreed context and cuts the dummy block into nonoverlapping context regions. `Context` specifies the ID, profile and existing directional capacities. The factory rejects duplicate IDs and unsupported mappings; its returned adapters have immutable profiles and no supported rebind or replacement constructor. No context/profile is passed to `receive`; the adapter runs the core for its own inbound domain and checks that its captured inbound binding still matches. A delayed old context receives under its own original mapping; an old frame routed to the new domain is refused. Global uniqueness of IDs, lifetime provisioning history, correctness of offline agreement and protection against rollback of trusted state remain assumptions. Python private attributes are not isolation boundaries.
- `send(str)` is for `text/1`, `send(tuple[Field, ...])` for `message/1`. The adapter counts the inner bytes by encoding before dispatch to the existing sender. Retransmission uses the saved core record; a newly authored modification to metadata must use a new core allocation. `receive(record, trusted_interval=..., permit_action=...)` returns only a local `MessageDecision`. `trusted_interval` is a caller-attested inclusive interval at this decision instant on the agreed scale, or `None`; unusable intervals are treated as unknown, not rounded/clamped. `permit_action=True` is an explicit input representing affirmative local permission for the specific contemplated action at that instant, not derived from any sender field. The result is an eligibility decision, not execution or permission for a later instant. No automatic acknowledgment, response, negotiation or action is emitted.
- The existing `Endpoint.receive` returns its local committed handoff without a presenting callback. On core refusal the adapter never parses or presents. On success in `text/1` the original text and locally bound peer remain unchanged, even if the text starts with the structured prefix. For `message/1`, only successful complete parsing produces `Presentation(peer, content, metadata)`; its metadata contains declared values, local expiry and requested-response-deadline labels, and the separate chronology-inconsistency warning. A refusal returns only a local reason and remaining attempts. Valid expired or uncertain content is still presented with the appropriate label but time-dependent action is ineligible. Policy is disabled by default. This is a local model result, not a rendering guarantee or durable application workflow.

## Reproduce

From the repository root, offline:

```sh
python3 -m reference.communications.message
python3 -m unittest discover -s tests -p test_message.py -v
```

The demonstration yields three new structured messages carrying the same expiry assertion, one delayed old ordinary-text frame and one negative control authored by the private lower-level sender (not a supported message API operation):

```text
on deadline within-validity eligible True record bytes 98 remaining attempts 6
late expired eligible False record bytes 98 remaining attempts 5
uncertain time-unknown eligible False record bytes 98 remaining attempts 4
delayed old binding 'OTP-MSG/1\n1 ! 6\nHi ✓\n4 ! 2\n90\n5 ! 6\ndevice\n'
unknown required: profile refused spent ((0, (0, 45)), (1, (45, 90)), (2, (90, 135)), (3, (135, 188))) remaining 3 replay replay
fresh send usage Usage(data_bytes=188, slots=4) auth bytes 16660 response frames 0
```

The 12 focused tests round-trip the specified valid examples and refuse the invalid examples, wrong criticality, duplicate extensions, malformed numbers and UTF-8, oversized values, unsupported response/reference syntax, trailing bytes and the 65th field. The exact maximal content-only message carries 4,076 data value bytes in a 4,096-byte structured payload; 4,077 content bytes exceed the envelope. Byte count is not character count. The test also verifies immutable provisioning, the delayed prior profile, the reverse direction, the entire 16-case C4.5 decision table, unusable clock evidence, independent response-deadline classification and negative local policy controls.

| Protected exchange observation | Evidence |
| --- | --- |
| Ordinary `Hi ✓` | 6 data bytes, 59 outer bytes, 1 slot (4,165 assumed authentication material bytes) |
| Structured example from C4.1 | 111 data bytes, 164 outer bytes, 1 slot. Byte-identical retry changes no allocation. |
| Modified ciphertext at expiry field | Symbolic invalid tag; verification debit retained, no spent interval or presentation. Original remains eligible for its first delivery. |
| Authored change from expiry `1797631291` to `1797631290` | Fresh slot 1 and interval `[111,222)`, expired interpretation at `1797631291` (within-validity for the prior frame). Both original and new frames have 111-byte payloads. Replay of original refuses. Total of 222 data and 8,330 assumed auth bytes. |
| Authenticated malformed/unknown-required inner payload | Parser observer sees the already-debited and committed sequence and interval. Refusal produces no presentation or eligibility even under an affirmative permission input; replay is denied before parser and without another debit. Unknown optional field has no application output. |
| Unsupported/missing local mapping or trusted peer-binding mismatch | Explicit negative control of provisioning failure. Fail closed after commit, without ordinary fallback; spent state persists. |
| Crash after core commit; malformed or invalid UTF-8 | No parser call, presentation or action. Crash/invalid committed UTF-8 retain spent records, replay refuses. Pre-allocation grammar rejection emits nothing and consumes no material. |

An authenticated expiry assertion is not evidence of actual time, freshness, delivery or sender intent beyond the asserted bytes. The original 90/91-second emergency deadline failure remains: the labeled late message may still be shown historically, and still misses its deadline; this model withholds time-dependent action, not stale-display scoring. C4.3 must address negotiation and durable request lifecycle before actual responses or actions are considered. Physical/operational evidence, actual authentication of these composed messages, and trust in time remain unestablished by this experiment.
