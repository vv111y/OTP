# D1.1 · Where a text message crosses the device boundary

In the [two-device trial](../../docs/architecture.md), trust the offline provisioner, each device's boot chain, protected processing and local controls. Treat the phone, transport and every inbound byte as [hostile](../../docs/threat-model.md). These are design requirements for synthetic trials. No board has been tested.

## Who can see or retain what?

| Path | Access during use | Intended persistent copies |
| --- | --- | --- |
| Physical source → offline health checks and conditioning → pairing link | Raw samples and derived material stay inside trusted provisioning. The link carries both directions' secrets. | Only batch identity, usable lengths and health outcome at the provisioner. No sample logs, spool or recovery copy. |
| Pairing link → A and B protected storage | Each device receives matching data pads and authentication material. Only protected processing reads those secrets in service. | One set per device, plus peer binding, roles, expiry and pool limits. Loss of either device threatens unused material in both directions. |
| Local keys → editor → protected sender | The keyboard, editor, local preview and sender see plaintext. Only the sender needs outbound secrets. | Sender reservation and release state survive reset. Keep drafts and an optional exact frame for retry in volatile memory only. |
| Frame port ↔ compromised relay | Public header, ciphertext, tag, timing and traffic volume. The host can link contexts, alter, delay, duplicate or suppress records. | Assume indefinite copies in queues, logs and backups. Expose no keyboard, screen mirror, storage or maintenance commands on this port. |
| Protected receiver → local display | Receiver uses inbound secrets. Only after acceptance may plaintext reach the text renderer, display buffer and reader. | Retain spent sequences, spent intervals and remaining attempts. No message history, crash dumps or screenshots. Clear buffers after use. |

## Pair offline

With the relay disconnected, check source health at startup and during acquisition. Stop and quarantine suspect output. Health checks cannot establish [entropy or independence](../../docs/projects/entropy.md). Bind one public context to the checked pair, session and batch. Partition fresh material by direction and purpose before loading either device. Compare peer, roles, batch and capacities on both trusted displays. Activate only after both loads and checks succeed. Quarantine both copies on interruption or mismatch. A hidden third copy defeats custody even if the displays agree.

## Send, receive and reply

Use the [56-byte fixture](../../specs/communications/envelope.md) as a trace template. Supply synthetic verification and decryption outcomes. The fixture demonstrates framing only.

1. A types the three-byte marker `Q7!` locally, checks B's identity and confirms. The protected sender reserves direction 0, data bytes `[32,35)` and authentication slot 7. Stop if either pool is insufficient. A [candidate scheme](../../research/authentication/bounds.md) budgets 4,165 secret bytes for this slot despite the 16-byte wire tag.
2. The protected sender owns encryption, tagging and release. Serialize the durable claim and release within this boundary. Never return a reusable permission to copyable application memory. Retire both allocations even on abandonment. Only the complete frame may pass to the relay.
3. B bounds each record to 54–4149 bytes and checks its exact structure with the [codec](../../experiments/communications/codec.py). Serialize [acceptance](../../specs/authentication/acceptance.md) per inbound context and direction. Check local eligibility, pool bounds, freshness, budget and record space. Durably debit one attempt before verifying the original header and ciphertext, here bytes `[0,40)`, against the separate tag.
4. On success recheck eligibility and freshness. Commit sequence 7 and the interval together before decryption. Show strict UTF-8 text once alongside locally bound A only if still eligible. Invalid text or late expiry leaves both entries spent.
5. B must confirm a fresh reply locally. Repeat the trace with direction 1, separate pools and sender state at B, independent acceptance records and budget at A. A relay receipt never authorizes a reply or proves display.

## Challenge the boundary

Start B with two attempts and no spent entries. Apply the first three rows in order. Refusals produce no preview or protocol reply.

| Relay action | Expected observation |
| --- | --- |
| Change byte 36 to `04` without extending the frame, then separately reflect a direction-1 frame to B | Reject both before verification. Two attempts remain. |
| Change only the last tag byte to `fe` and supply a failed verdict | One attempt remains. Slot 7 and its data range are still eligible. |
| Deliver the original with a passing verdict, then replay after restart | Last debit may finish. Only the first delivery displays. Both spent records survive. Further verification stops at zero. |

From the repository root, run `python3 -m experiments.lifecycle.emission`. Copying the application after a separate check permits two fresh outputs for one reservation. The model with independent release refuses the second. It assumes the emitter survives copying and rollback.

## Other paths into trusted state

- **Power and reset.** Treat external power as interruptible. After a timeout retry only an intact saved frame byte for byte. Reset loses that copy. Burn uncertain reservations and halt affected contexts if durable state is suspect. A receiver reset after commit can lose the display. Never refund a verification debit.
- **Debug and test.** Require readout and trace disabled before loading material. Refuse provisioning if the lock cannot be checked. Treat unexpected debug access as compromise and retire the batch.
- **Boot and updates.** Require locally authorized offline updates, a trusted boot verifier and persistent downgrade protection. Refuse unverified images. An interrupted update must preserve state or halt. A trusted but malicious image could expose all secrets.

Power leakage, fault resistance, remanence, lock enforcement and rollback protection remain unmeasured. Neither local displays nor this model can rule out physical observation or a compromised trusted component.
