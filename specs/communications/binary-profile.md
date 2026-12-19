# C3.4 · Binary objects inside v1 text

A sender can carry arbitrary bytes through the existing [v1 envelope](envelope.md) by encoding each chunk as strict ASCII text. This proposal specifies a new **binary/1** binding. It leaves v1 version 1, type 1, the 37-byte header, verification input, 16-byte tag and 4,096-byte protected limit intact. It provides no separate file signature or delivery guarantee.

## Boundary and compatibility

Use the [offline pairing contract](../../research/provisioning/ceremony.md) with a fresh context, fresh material and the same immutable profile in both directions. Both endpoints must explicitly support binary/1. Reject unsupported or conflicting provisionings before use, including an attempt to change an existing text/1 or message/1 context to binary/1. Never infer a profile from plaintext. A delayed record uses its original binding while eligible.

The sender validates and encodes before allocation. Inside the trusted receiving child, follow [core acceptance](../authentication/acceptance.md) through eligibility checks, attempt debit before tag verification, post-verification recheck, spend commit, decryption and strict UTF-8 handoff as in [C4.6](../../research/communications/structured-interop.md). Only then may a binary/1 receiver parse the inner record and base64. Core refusal never enters this parser. A genuine invalid inner record retains its debit and spend, with no object update, text fallback, preview or automatic reply. The existing text and message implementations do not yet implement binary/1.

## Protected grammar

Exactly 64 header bytes precede the body. Use a single ASCII space between fields, one LF after the index, no CR, BOM, extra separators or trailing newline. Numbers are unsigned, zero-filled, fixed-width lowercase hexadecimal, most significant digit first.

| Byte range | Value |
| --- | --- |
| [0,10) | Literal `OTP-BIN/1` and a space |
| [10,12) | `D` (data) or `C` (cancel) and a space |
| [12,29) | 16 hex digits for object ID and a space |
| [29,46) | 16 hex digits for total original bytes L and a space |
| [46,55) | 8 hex digits for chunk count K and a space |
| [55,64) | 8 hex digits for zero-based index i and LF |

- K = max(1, ceil(L / 3024)), at most 4,294,967,295. Thus L is at most 12,987,981,100,080 bytes. Check bounds before arithmetic and use exact integer operations.
- For D, require i < K. Each nonfinal chunk has 3,024 bytes. The final one has L − 3024 × (K − 1), including zero for an empty object. Encode each chunk independently with standard base64 (alphabet A–Z, a–z, 0–9, plus and slash, mandatory `=` padding where needed, zero unused bits). Require the exact encoded and decoded lengths, strict decoding and byte-identical re-encoding. The empty object uses one D record with an empty body.
- For C, require the same L and K, index `ffffffff` and no body. This index is impossible for D.

## Object lifetime

Use (provisioned context ID, direction, object ID) as the key. A sender assigns each ID only once per direction and context, without wrap, even after loss or cancellation. Fix the source object, L and K before sending. A fresh retry of the same chunk keeps its inner bytes and takes new core allocations. A saved retry is the exact original wire frame.

1. Set local limits on object size, concurrent objects, staged bytes and retained IDs before accepting traffic. Check available capacity before staging, never preallocate from an untrusted length. Refuse excess without evicting live or terminal state. Halt the context if terminal state cannot be retained or history is uncertain.
2. The first valid record fixes L and K. Stage D by index in any order. An identical repeated index adds nothing. Conflicting bytes or conflicting valid dimensions under a pending key invalidate that object permanently. A missing index prevents release regardless of total bytes received.
3. A valid C arriving first or while pending discards pending bytes and permanently cancels the key, even if data arrives later. Cancellation must be received to have effect. A lost or late cancellation cannot recall completed output.
4. Serialize decisions. Release once as inert bytes only when every index is present, concatenation in index order has exactly L bytes and the key is marked complete. Retain complete, cancelled and invalid keys while the context is eligible. Subsequent records for them cannot reopen or release anything. No persistence or exactly-once external action is assumed.

## Lengths and vectors

For n original bytes in D the protected size N = 64 + 4 × ceil(n / 3). The largest useful chunk holds 3 × floor((4096 − 64) / 4) = 3,024 bytes. For C, N = 64. Each fresh send consumes N data bytes and one [4,165-byte authentication slot](../../research/authentication/reference-tags.md). Each transmission costs N + 53 wire bytes. Saved retransmissions add only wire bytes at the sender. Count receiver attempts under core rules, including a first arrival after loss and no new attempt for a committed replay. Length, direction, timing and retry patterns remain observable.

| Original bytes | Protected bytes by record | Total wire bytes |
| ---: | --- | ---: |
| 0 | 64 | 117 |
| 1, 2 or 3 | 68 | 121 |
| 1,000 | 1,400 | 1,453 |
| 3,024 | 4,096 | 4,149 |
| 3,025 | 4,096 + 68 | 4,270 |

With no retries or cancellation a whole object costs 64K + 4 × ceil(L / 3) data bytes since full chunks are multiples of three. The [B2.2](../../docs/media-workloads.md) 10 GB file repacked this way takes 3,306,879 records and 13,544,973,592 data bytes. This changes packetization, so its illustrative loss counts cannot simply carry over. A separate raw binary envelope could avoid base64 expansion, but would need a new type, agreed parsing and acceptance rules, and separate interoperability review.

Synthetic inputs below use `\n` to denote one LF.

| Protected input or change | Required outcome |
| --- | --- |
| `OTP-BIN/1 D 0000000000000001 0000000000000003 00000001 00000000\nAP+A` | Deliver hex 00 ff 80 under binary/1 |
| Same payload under text/1 or inside message/1 content | Preserve literal text, no binary decoding |
| Same bare payload under message/1 | Refuse malformed message, no fallback |
| Replace body with `AP-A`, append LF, or change count to 2 | Refuse |
| For L = 1 use `AA==`, then independently try `AB==` or `AA` | Only the first is canonical |
| `OTP-BIN/1 C 0000000000000001 0000000000000003 00000001 ffffffff\n` before the first example | Cancel even with no prior data, then suppress delivery |

Run `python3 -m unittest discover -s tests -p test_binary_profile_spec.py -v` for independent grammar and size checks. C3.1 owns actual-tag transport and assembly tests.
