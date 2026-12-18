# C1.1 · Text envelope v1

One transport record carries exactly one binary frame. The [relay](../../docs/architecture.md) sees the header, ciphertext and tag. It can link frames by context and observe direction, order indicators, pad offsets, length and timing. The header carries no timestamp. The recipient uses its own context expiry policy.

## Byte layout

Offsets start at zero. Ranges exclude the right endpoint. All integers are unsigned, fixed-width and big-endian. There are no optional fields, alignment bytes, padding or terminators.

| Byte range | Field | Width in bytes | Meaning and limits |
| --- | --- | ---: | --- |
| [0, 1) | `version` | 1 | Exactly 1 |
| [1, 2) | `type` | 1 | Exactly 1 for text |
| [2, 3) | `direction` | 1 | 0 for A to B, 1 for B to A, with roles fixed at provisioning |
| [3, 19) | `context_id` | 16 | Opaque public identifier for one provisioned pair, session and batch |
| [19, 27) | `sequence` | 8 | Zero-based index of fresh tag material for this context and direction |
| [27, 35) | `offset` | 8 | Zero-based byte position in the corresponding data pool |
| [35, 37) | `length` | 2 | Ciphertext byte count N, from 1 to 4096 inclusive |
| [37, 37 + N) | `ciphertext` | N | Encrypted strict UTF-8 text, sized in bytes |
| [37 + N, 53 + N) | `tag` | 16 | Public, opaque verification input. This experimental width implies no forgery bound. |

Authenticate the original 37 public header bytes followed by all N ciphertext bytes, in order. The tag itself is outside this input. Only the text is encrypted. Each direction has distinct data and authentication pools. Sequence and offset must never wrap. Retransmission repeats the complete saved frame unchanged.

## Structural rejection

Before requesting any protected operation, reject records outside 54–4149 bytes, unknown version or type, undefined direction, N outside its bounds, or a total byte count other than `53 + N`. Discard the entire record on error, including trailing bytes or a concatenated second frame. Reject `offset > 2^64 - N` using mathematical integers or an equivalent checked comparison. The last valid interval can end exactly at the exclusive bound `2^64`.

Parsing leaves protected state unchanged. A well-formed frame still needs the [receiver acceptance checks](../authentication/acceptance.md), including local pool limits, direction, authenticity and replay state. Decode text only after authentication and decryption. Never display malformed UTF-8 or substitute replacement characters.

## Synthetic frame

This example is 56 bytes. Each line is one field in table order. Whitespace is for presentation only.

```text
01
01
00
000102030405060708090a0b0c0d0e0f
0000000000000007
0000000000000020
0003
a1b2c3
f0f1f2f3f4f5f6f7f8f9fafbfcfdfeff
```

Sequence 7 selects authentication slot 7. Data occupies positions [32, 35). The authenticated input spans frame bytes [0, 40), followed by the placeholder tag at [40, 56). Both encrypted payload and tag are dummy bytes. This fixture tests framing only.

**Rejection example.** Change byte 36 from `03` to `04` without appending data. The declaration now requires 57 bytes. Reject the 56-byte record before verification, even if a transport claims delivery succeeded.
