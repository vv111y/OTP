# C4.6 · Structured messages in the reference-tag receiver

[Run the witness](../../reference/communications/structured_interop.py) and [the controls](../../tests/test_structured_interop.py) offline from the repository root with Python 3.11 or later.

```sh
python3 -m reference.communications.structured_interop
python3 -m unittest discover -s tests -p test_structured_interop.py -v
```

## Boundary

Use `with structured_pairs(contexts, material) as pairs` with the [C4.2](message.md) tuple of `Context` specifications and a public dummy block. The same validation and slicing rules apply. Each binding owns a separate pair of [C2.3](interop.md) children and disjoint directional data and tag regions. Lifetime uniqueness and correct provisioning across separate runs remain assumptions.

The trusted test driver submits a string for `text/1` or a tuple of fields for `message/1`. It validates and encodes the latter before the sender child allocates, encrypts and tags. Only the immutable v1 record passes through the modeled relay. An identical retry uses the saved record. The local receiving driver prefixes **only the test-control command**, never the record, with an attested interval and permission flag. The receiver child separates these inputs before running the original core. No profile selector comes from the frame, the caller at receive time or the payload prefix.

Inside that child the verified and committed strict UTF-8 handoff goes to the [shared C4.2 decision](../../reference/communications/message.py). Only a structured binding invokes the parser. The test pipe returns the resulting local `MessageDecision`, with no raw handoff or fallback text on refusal. `state()` reports child PID, outbound usage and inbound snapshot. `decode_trace()` reports parser call count, latest parser PID and the store snapshot at parser entry, including failed parses. Neither diagnostic guides allocation or acceptance.

## Observations

The demo sends three 45-byte structured payloads with expiry 90 and a device response request. With affirmative local permission, [90,90] is within validity and eligible for consideration, [91,91] is expired and [90,91] is time-unknown. The latter two retain labeled historical content and block time-dependent action. No response or action executes.

A lower-level test sender then authors a genuine 53-byte payload with an unknown required extension. All four sends consume 188 data bytes and 16,660 authentication bytes. The receiver begins with five attempts.

| Final deliveries | Attempts left | Parser calls to date | Committed end offset | Outcome |
| --- | ---: | ---: | ---: | --- |
| Changed tag on the fourth record | 1 | 3 | 135 | Invalid tag |
| Genuine fourth record | 0 | 4 | 188 | Profile refusal without presentation |
| Saved identical retry | 0 | 4 | 188 | Replay refusal |

Additional controls reproduce both 56-byte C2.3 text vectors byte for byte, exchange structured text in both directions, and deliver delayed syntax-looking text literally under the old binding. Wrong domain, truncated record, modified expiry ciphertext, replay and exhaustion never reach the structured decoder. A genuine missing delimiter consumes its interval before refusal. Tests check the child response before driver reconstruction and compare the snapshot at parser entry with the expected debit and spent records.

Public fixtures provide no secrecy. The driver sees synthetic inputs, outputs and diagnostic state. Process separation assumes trusted serialized control and offers no durable storage, restart safety, actual clock evidence, hardware isolation or operational assurance. Eligibility is local to this decision instant. Negotiation, response matching and later action remain separate work.
