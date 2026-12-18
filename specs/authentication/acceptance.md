# A1.1 · When may a receiver display a text message?

A receiver may display text only after checking the frame, verifying its tag, recording first use durably and decoding the decrypted bytes as strict UTF-8. This is a proposed rule for synthetic trials. A test supplies the verifier's verdict. The 16 placeholder tag bytes establish no security property.

## What the tag must bind

Verify the exact 37-byte canonical header followed by the ciphertext in the [v1 envelope](../communications/envelope.md). Supply the 16-byte `tag` separately to the verifier. Never reconstruct the authenticated bytes from a permissive parse.

| Bound field | Meaning and check |
| --- | --- |
| `version`, `type` | Bind the interpretation. Require version 1 and text type 1. |
| `context_id` | The 16 public bytes must select one provisioned pair, session and batch. Never let a packet create, renew or remap that association. |
| `direction` | Require the locally expected inbound direction, 0 for A to B or 1 for B to A. Opposite directions use separate pools. |
| `sequence` | Zero-based index of a fresh authentication slot and replay identifier within the context and direction. Require an existing slot. No wrap or reuse for a new message. |
| `offset`, `length` | Bind exactly the data interval `[offset, offset + length)`. Require 1–4096 bytes, an exact ciphertext length and a range inside the provisioned data pool. The exclusive end may equal 2^64 but cannot exceed it. Check without integer wrap. |
| `ciphertext` | Bind every encrypted byte to this header. Do not decode or display anything from an unverified payload. |

The authentication and data pools are disjoint. A receiver uses the trusted context to select the peer and pools. A relay's sender label has no authority.

## Decision order

Serialize decisions per inbound context and direction. Keep spent sequences, spent data intervals and the remaining verification budget across restarts. Never evict a spent entry while the context is eligible for delivery. Refuse processing if the record cannot be trusted, including after possible rollback.

Process the rows in order and stop on any failure. A refusal releases no message, sender label, preview or protocol-specific reply to the relay. A trusted local status indicator may report a service fault without quoting packet content.

| Condition | State change | Display |
| --- | --- | --- |
| Malformed envelope, unsupported format, unknown or locally expired context, wrong direction, out-of-pool index or interval | None | None |
| State uncertain | Halt this context until safe recovery | None |
| Sequence already spent or interval overlaps a spent interval, even with a different sequence | None | None |
| No verification budget or no capacity to retain a new record | Stop new attempts until safe recovery | None |
| Eligible for verification | Durably debit one attempt **before** verifying. If the debit is uncertain, halt. An invalid tag or interrupted check cannot advance replay state or consume the claimed data range. | None |
| Tag verified | Recheck expiry, freshness and trusted state. Refuse on failure with only the debit retained. Halt on uncertain state. Otherwise commit both sequence and interval together before decrypting. An uncertain commit halts the context. | None yet |
| Committed record, context expired or invalid UTF-8 | Keep both entries spent. Never substitute replacement characters | None |
| Committed record, valid text, context still eligible | Keep both entries spent | Show the text once on the trusted display with the locally bound peer |

The last permitted attempt may finish. Further attempts stop when the budget reaches zero. Count failures even if they target the same slot. [A1.2](../../docs/projects/authentication.md) must justify the limits on repeat attempts, total attempts and observable feedback before any real verifier is considered. A hostile relay can exhaust a finite budget.

## Walkthrough

Use the [synthetic frame](../communications/envelope.md) with context `000102030405060708090a0b0c0d0e0f`, inbound direction 0, sequence 7, offset 32, length 3 and ciphertext `a1b2c3`. Assume the context is active, both pools cover the request, no positions are spent and two attempts remain.

1. Change the direction to 1. Refuse before verification. Both attempts remain.
2. Restore direction 0 but change the last tag byte from `ff` to `fe`. Debit one attempt, then let the synthetic verifier reject this modified frame. One attempt remains. Sequence 7 and bytes 32–34 remain unspent.
3. Restore the original tag. Debit the last attempt before the synthetic verifier accepts the frame. After rechecking eligibility, commit sequence 7 and `[32,35)`. Decode the test’s synthetic plaintext and display once if valid and still eligible. A newly expired context suppresses display without undoing the commit.
4. Receive the saved frame again after restart. Refuse as a replay. A different sequence claiming `[34,37)` also fails the overlap check.
5. From the original starting state, expire the context locally before arrival. Refuse even a previously genuine frame. No packet can reset expiry.

With budget available, an unseen sequence 6 using `[29,32)` can arrive after 7. Gaps do not consume material. A crash after commit but before display can lose a message. A retry under a new sequence and range can repeat its meaning. No timestamp attests to the age of a first delivery, and receiver checks cannot undo sender-side pad reuse.
