# H1.2 · When to stop, retry or send again

Use the [dedicated device](../../hardware/design/data-flow.md) for these prompts, controls and any accessible equivalents. Keep them off the [relay](exposure.md). These are proposed screens for a synthetic trial. No device or user study has tested them.

## Six decisions

| Situation | Trusted local text | Operator choice and effect |
| --- | --- | --- |
| Unknown identity at send | “No verified recipient. Sending blocked.” | **Cancel** before reservation. To proceed, meet the peer and pair offline. An unknown incoming context is silently discarded. |
| New device at pairing | “Replacement device. Check both displays before pairing.” | **Cancel** on doubt. Ignore relay requests to change devices. Retire the old pairing. Load a fresh batch under a new context offline. **Activate** only after both loads succeed and peer, roles, batch and capacities agree. Quarantine both copies on interruption or mismatch. |
| Invalid tag | Screen unchanged. Standing help reads “Only verified text appears here.” | **Wait** or check independently if urgent. Never offer to open or retry a rejected packet. The check costs one attempt. The claimed sequence and range remain unspent at the receiver. |
| Low capacity before send | “3 data bytes needed. 8 left. No authentication slots left.” | **Cancel** or **Replenish offline**. Replenishment uses the fresh batch and new context procedure above. Never reset counters or reload old material. Block a fresh send if either pool falls short. Shorter text cannot replace a missing slot. |
| Storage unavailable | “Cannot verify saved state. Sending and receiving paused.” | **Close** the warning. Keep the affected context halted until durable state is trustworthy. If rollback cannot be ruled out, retire it and pair afresh. Never restore a backup or clear spent records to make room. |
| Possibly stale alert | Show the locally bound peer beside accepted text and warn “Age unknown. Confirm before acting.” For an expired pairing, local status reads “Pairing expired.” | **Dismiss** and confirm the instruction independently with the known peer. An expired context cannot display a message or be renewed by a packet. |

On **every inbound refusal**, follow the [acceptance rules](../../specs/authentication/acceptance.md). Show no sender label, message or preview. Send no packet-specific reply. Local service status is independent of any rejected packet. At zero attempts or without room for a new record, stop new checks.

## What survives cancellation and retry?

- **Cancel** before reservation spends nothing. After reservation, retire both the data range and authentication slot permanently. Retire uncertain reservations too. Halt while durable state is in doubt. Cancellation cannot recall a frame already released.
- **Retry saved frame** repeats the complete original bytes only while the trusted sender retains that exact frame for this send and the pairing remains eligible. No new encryption, tag or allocation. A relay receipt cannot establish display.
- **Send as new** requires explicit confirmation, a fresh range and a fresh slot, even for identical words. Warn “The first message may already have arrived.” Check independently before repeating an instruction.

## Walk through the failure cases

1. Compare the [two timeouts](../lifecycle/live-results.md). Show “Delivery unknown” for both. Loss after claim but before output leaves no retry copy. Loss of the reply after output allows an exact retry until reset clears the copy. Never infer a safe retry from the timeout alone.
2. Start with two attempts and the [v1 example](../../specs/communications/envelope.md). Supply a failing verdict for an altered tag, then a passing one for the original on the final debit. A reset or expiry after committing sequence 7 and `[32,35)` but before display loses the text. Both entries stay spent. Replay cannot recover it. Never refund a debit. Halt on an uncertain debit or commit.
3. In a separate run with budget left, deliver unseen sequence 6 over `[29,32)` after 7. Valid text can display once with the age warning. V1 has no timestamp. Repeat from the same initial state with local expiry before arrival. Expect no display and no debit.

## First delivery can already be late

**The current receiver fails the [emergency profile](../../workloads/messages.json) under delay.** The profile permits zero deadline misses and zero stale displays. A warning can help the operator decide what to do, but a late display still counts against both limits.

Run `python3 -m unittest discover -s tests -p test_profile_receiver.py -k first_emergency_display_age -v`. In this [synthetic check](../../tests/test_profile_receiver.py), one station has four verification attempts after 364 idle days. Set time zero at the first alert. Hold sequence 0 while 1 and 2 arrive at 15 and 30 seconds. Both display. Vary only the first arrival of sequence 0 or the local pairing status. The table scores sequence 0 alone.

| First arrival of 0 | Receiver decision | Attempts left | Deadline miss | Stale display |
| --- | --- | ---: | --- | --- |
| 90 s, active | Display once | 1 | No | No |
| 91 s, active | Display once | 1 | Yes | Yes |
| 90 s, locally expired | Refuse | 2 | Yes | No |

Only the observer knows the generation and arrival times. It scores display at arrival with no processing delay. In both active trials the receiver sees identical bytes and state, accepts the unused range and refuses a subsequent replay without another debit. Sequence order alone cannot tell it which side of the deadline the alert arrived on. Local expiry can suppress a display but cannot deliver a missing alert.

Keep the age warning and seek independent confirmation before acting. Do not rely on this design for time-critical instructions. Revisit that decision only with evidence for both age and timely delivery under the proposed operating assumptions. This check models neither transport nor a physical display.

## Optional coordination in later profiles

The [coordination plan](../../docs/coordination.md) separates sender-declared message validity from pairing expiry. A later profile can present a genuine expired message with its authenticated expiration and a warning, allowing the recipient to decide how to use it. Show time uncertainty explicitly. An optional requested response can become overdue without revealing why it is missing. These are requirements for an opt-in profile, not behaviour implemented by the baseline receiver. Preserve the original deadline failure above for comparison.
