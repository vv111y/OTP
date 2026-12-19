# C4.1 · Encrypted message profile, version 1

This is a proposed representation for the synthetic pilot, not a deployed protocol or an implemented codec. It changes neither the [v1 outer envelope](envelope.md) nor the [A1.1 acceptance checks](../authentication/acceptance.md). The [coordination design](../../docs/coordination.md) motivates the fields. Clock interpretation, validity, presentation and actions belong to C4.5; constructing and interpreting these bytes at the committed-message boundary belongs to C4.2. Negotiation and request lifecycle belong to C4.3.

## Profile binding

Both peers provision the same immutable mapping from each 16-byte v1 context ID to its peer association, roles, batch and payload profile/version. The pilot supports two mappings: `text/1` (ordinary strict UTF-8 as before) and `message/1` (the structured grammar below). A context has exactly one such profile in both directions; switching profiles or versions requires a fresh context and fresh disjoint pools. Do not reuse or remap a context ID, and do not infer the mapping from an incoming packet or the plaintext. Keep the prior binding for its own eligible in-flight frames; retiring a context prevents further acceptance under A1.1, not reinterpretation under a new profile.

The outer authenticated input already covers the context ID, direction, sequence, offset, length and ciphertext. Under A1.2's assumptions, this binds the payload to its locally provisioned interpretation; it does not itself authenticate the provisioning procedure. A local mapping disagreement or rollback violates the trust assumptions. The pilot assumes the peers establish the mapping correctly offline, not by any discovery or negotiation mechanism.

The receiver first runs the unchanged core acceptance path, including durable-modeled verification debit, successful verification and committed spent sequence and interval before decryption. Strict UTF-8 is required. C2.1's accepted local Decision is the pre-presentation handoff; the caller must associate that accepted result with the **same** locally bound context that the core actually verified (for the one-context endpoint, its provisioned inbound domain). Do not select a profile using an unauthenticated header, a caller's unrelated context, or a payload prefix. After acceptance:

- `text/1`: the complete decoded text is ordinary text, including text that resembles the grammar below. Do not parse it as metadata.
- `message/1`: validate the complete canonical representation before delivering any parsed content or metadata. Unknown profile/version, missing trusted mapping, or malformed/unsupported structured representation must not fall back to ordinary text.
- Semantic or representation refusal after core acceptance leaves its debit and spent record intact, with no message-specific display, response or action. No parser result can reset core budgets, change context eligibility or unspend material. A sender constructs and validates the representation before a fresh allocation; after release, changed fields require a fresh message, never reuse of a slot or data interval.

This boundary assumes the [C2.1 synthetic model](../../reference/communications/exchange.py) supplies the committed decision locally, not to the relay. Actual tag checking and durable persistence are separate work. No claim of nonrepudiation, timing certification, metadata traffic hiding or delivery guarantee follows.

## Canonical byte grammar

Use exactly the ASCII prefix `OTP-MSG/1\n`, where `\n` is a single LF byte (0x0a), followed by one or more fields with this byte grammar:

```text
field = id SP flag SP length LF value LF
id = canonical decimal integer in 1..65535
flag = "!" or "?"
length = canonical decimal integer in 1..4096
value = exactly length bytes of strict UTF-8
```

`SP` is one ASCII space. Canonical decimal is ASCII digits only, no leading zeros unless the value is zero (zero is not valid for an ID or field length). No CRLF substitutions, extra spaces, escaping, whitespace removal, padding, or trailing bytes. All lengths count UTF-8 **bytes**, not characters. A field value may include LF or other Unicode scalar values; its byte count, not a delimiter search, determines its end. Require strict UTF-8 for the entire payload and each value, including fields the receiver will skip. No normalization or replacement; the exact Unicode scalar sequence is the content, not an equivalent normalization or a rendering.

Fields appear in strictly increasing numeric ID order. No duplicates, including unknown IDs. Include field 1 exactly once. There are at most 64 fields in this pilot. The total prefix, headers, values and delimiters together must fit the unchanged v1 length of 1–4096 bytes. The minimum structured message is 18 bytes. A parser can consume the prefix, then scan each header up to its LF using at most 13 header bytes (including LF), validate the integers and limits, consume exactly the indicated value bytes plus one LF, and continue until the exact payload end. Missing bytes or a surplus that is not another valid field is refusal. Check bounds before taking a slice or converting an integer; never allocate by an oversized declared length, recurse, or search for nested syntax inside an arbitrary field.

The full field collection (including any unknown optional fields) has one encoding: fixed prefix, sorted unique IDs, canonical header numbers, literal values and exact delimiters. There is no ambiguity from alternate number spellings, reordered fields or embedded newlines. Two messages differing in ignorable fields can have the same understood semantics, not the same encoded collection.

## Fields and extension rules

Presence and criticality are different. The content field is mandatory. All other listed fields may be absent, but **if present** must be marked `!` (required interpretation); a receiver must not silently discard expiry or request semantics. All listed fields have the following value grammar; unknown IDs are handled as specified below.

| ID | Name | Value grammar |
| --- | --- | --- |
| 1 | Content | Nonempty strict UTF-8 text, exact as given; no structured recursion |
| 2 | Creation time | Timestamp |
| 3 | Send time | Timestamp |
| 4 | Expiration | Timestamp, absent if sender declares no expiration |
| 5 | Requested response | Exactly one of ASCII `device`, `recipient`, `substantive`; a request, not evidence of response |
| 6 | Requested response deadline | Timestamp; present only if field 5 is present |
| 7 | Message reference | Exactly `context/direction/sequence`: 32 lowercase hexadecimal context digits, one slash, `0` or `1`, one slash, 16 lowercase hexadecimal sequence digits, 51 ASCII bytes total; sequence is the zero-based uint64 outer index |

A timestamp is a canonical ASCII decimal integer in 0..18446744073709551615 (uint64), in whole seconds since 1970-01-01T00:00:00Z on a POSIX-like scale with every day 86400 seconds, not milliseconds and not a leap-second notation. Zero is a valid assertion, not an absence sentinel. No timezone offset, fraction, sign or Boolean. Do not infer any clock accuracy or impose ordering between fields 2, 3, 4 and 6 in this representation. C4.5 establishes which assertions are usable, how to handle inconsistency and uncertainty and what recipients decide. Future timestamp precision or units require explicit versioned semantics; this pilot has no hidden conversion.

The response names distinguish device acceptance, recipient acknowledgment and substantive response; this specification only encodes a request and optional deadline. A reference is the authenticated identity of the intended earlier message as asserted by the sender, not a proof of its receipt or an authorization to act. Its context must resolve to the locally bound peer, profile and version when a later workflow interprets it; direction and sequence identify the frame under that binding. Do not infer a response, update, challenge, action or transition solely from a reference. Neither automatic responses nor reference validation/negotiation state machines are implemented by this representation.

IDs 8–65535 are reserved extension numbers. A later agreed extension may assign such a number once within `message/1`, with a value grammar and fixed criticality. Never reassign an existing number or change its meaning within that version. `?` explicitly marks a field whose meaning is safe to ignore; an older reader can skip its validated bounded value without acting on it. An extension whose interpretation is required for safe use must be marked `!`, never `?`. Unknown `!` means refuse the whole message before presentation or action; it is not an instruction to negotiate or downgrade. A known ID with the wrong flag or invalid value is malformed, including a flag mismatch for known fields whose presence is optional. An unknown optional field conveys no authorized semantics to an older reader, and the sender must not rely on processing it. Receivers cannot determine sender intent from an unknown value. Unsupported versions refuse under `message/1`; no version guessing or reinterpretation of an old context.

## Examples

Byte literals below use Python escape notation: concatenation inserts no bytes. They are synthetic decrypted payloads, not actual pads or ciphertexts.

```python
plain = b"OTP-MSG/1\n1 ! 5\nHello\n"
structured = (
    b"OTP-MSG/1\n1 ! 6\nHi \xe2\x9c\x93\n"
    b"2 ! 10\n1797631200\n3 ! 10\n1797631201\n"
    b"4 ! 10\n1797631291\n5 ! 9\nrecipient\n"
    b"6 ! 10\n1797631300\n"
)
```

| Payload / context mapping | Representation result |
| --- | --- |
| `plain`, `text/1` | All 22 bytes are ordinary text, including the prefix and field syntax |
| `plain`, `message/1` | Content `Hello`, no declared expiry and no response request |
| `structured`, `message/1` | Content `Hi ✓`, four declared timestamps and a recipient response request; no validity or action conclusion yet |
| `plain + b"7 ! 51\n000102030405060708090a0b0c0d0e0f/0/0000000000000007\n"`, `message/1` | A syntactically valid reference, no inference of the referenced message's state |
| `plain + b"65535 ? 1\nx\n"`, `message/1` | Skip the explicitly ignorable unknown extension; content remains `Hello` |
| `plain + b"65535 ! 1\nx\n"`, `message/1` | Unsupported required interpretation; refuse |
| `plain + b"1 ! 1\nx\n"`, `message/1` | Refuse duplicate and nonincreasing ID |
| `plain + b"4 ? 1\n0\n"`, `message/1` | Refuse wrong criticality for known expiry |
| `plain + b"6 ! 1\n0\n"`, `message/1` | Refuse deadline without request |
| `plain + b"4 ! 2\n01\n"`, `message/1` | Refuse noncanonical timestamp |
| `plain + b"4 ! 20\n18446744073709551616\n"`, `message/1` | Refuse timestamp above uint64 maximum |
| `b"OTP-MSG/1\n01 ! 1\na\n"`, `message/1` | Refuse noncanonical ID |
| `b"OTP-MSG/1\n1 ! 01\na\n"`, `message/1` | Refuse noncanonical length |
| `b"OTP-MSG/1\n1 ! 1\na"`, `message/1` | Refuse missing final LF |
| `b"OTP-MSG/1\n1 ! 1\n\xc3\xa9\n"`, `message/1` | Refuse declared length splitting a multibyte character |
| `b"OTP-MSG/1\n1 ! 1\n\xff\n"` | Invalid UTF-8; core refuses after commit, not a profile parse |
| `b"OTP-MSG/1\n2 ! 1\n0\n"`, `message/1` | Refuse missing content |
| `b"OTP-MSG/1\n2 ! 1\n0\n1 ! 1\na\n"`, `message/1` | Refuse reordered IDs |
| `plain + b"x"`, `message/1` | Refuse trailing partial field |
| `plain.replace(b"/1", b"/2", 1)`, `message/1` | Refuse unsupported version (despite matching known field syntax) |

When both bindings coexist, a delayed authentic frame from the old `text/1` context containing `plain` remains literal text even after a new `message/1` context is enabled. The same bytes deliberately authored in the new context carry structured content. If the old context is retired or already spent, the core refuses it before presentation. Rewriting its outer context would require verification under the target context's independent authentication material and an unauthorized tag match to pass; A1.2 bounds that event under its stated assumptions, not absolutely. The mapping—not the marker—prevents ambiguity.

## Bounds and accounting

An encoded field with decimal header lengths `d(id)` and `d(n)`, and `n` value bytes, costs `d(id) + d(n) + n + 5` bytes (two spaces, flag and two LFs). Prefix costs 10. A minimum 1-byte content-only structured payload costs 18; a content-only 4076-byte value costs exactly 4096 bytes, while 4077 would cost 4097 and is not a legal v1 payload. For messages with metadata the maximum content size is lower; count the actual encoded UTF-8 bytes before reservation.

| Example | Data pad bytes N | Outer record bytes N+53 | Fresh total secret bytes, byte-aligned A1.2 N+4165 |
| --- | ---: | ---: | ---: |
| Ordinary `Hi ✓` | 6 | 59 | 4171 |
| `plain` | 22 | 75 | 4187 |
| `structured` | 111 | 164 | 4276 |
| Maximal content-only structured | 4096 | 4149 | 8261 |

Every fresh message still consumes one slot and exactly N independent data-pad bytes. The [A1.2 construction](../../research/authentication/bounds.md) authenticates the original 37-byte header plus N ciphertext bytes, then appends 4096−N zero bytes internally for a fixed 33064-bit input; no new outer header fields or hash-input format. Each slot uses 33191 independent Toeplitz bits plus 128 independent mask bits (33319 secret bits, 4165 bytes when aligned with one unused bit). The same conditional unauthorized-verification bound min(1,Q/2^128) applies over the same lifetime cap Q, provided A1.2's assumptions hold. Interpretation adds no tag comparison, refund or fresh attempt, and a response is another new authenticated message with its own slot, not a metadata side effect. Metadata bytes still affect ciphertext size and therefore public length; no cover traffic or hidden delivery timing is provided by this format.

Run the [format sizing witness](../../tests/test_message_profile_spec.py) with:

```sh
python3 -m unittest discover -s tests -p test_message_profile_spec.py -v
```

The witness checks byte counts and actual v1 codec boundaries for the examples without implementing a message decoder. C4.2 must test the full valid/malformed examples, unknown required versus ignorable fields, delayed prior context and spent-record preservation through the actual post-commit/pre-presentation path. C4.5 must decide expiry and uncertain time independently of encoding. The syntax design does not alter the existing emergency deadline counterexample.
