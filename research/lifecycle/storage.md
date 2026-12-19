# L3.1 · State that must survive a restart

A reboot can cost a message and its entire reservation. It must never restore the right to spend either pool, repeat a verification without paying for it, or present a committed frame again. This is a proposed storage contract for the [device boundary](../../hardware/design/data-flow.md). No existing process, medium or driver is claimed to meet it.

## One identity, two local histories

Use the [E3.1 inventory and interlock](../provisioning/ceremony.md). Store the ordered device identities, session, batch ID, 16-byte context ID, local role, v1 envelope, immutable profile, eligibility and expiry policy, usable length, four labelled regions, directional capacities and attempt limits. Bind these to the actual protected pool allocation, including its issuance generation. A valid manifest beside a different block must fail. Assume a trusted loader and an integrity check covering the binding and underlying storage. Never expose material or material-derived check values to the relay.

Reserve the batch and context in protected issuance history before loading. Both devices must finish and compare their ready and activation records under the interlock before service. Persist quarantine, expiry, loss and retirement decisions. Keep used IDs ineligible even after discarding the pools. Interrupted pairing requires quarantine on both sides and fresh IDs. Loss affects every binding on that device. The other endpoint needs independent notification. A new pairing neither resets nor reinterprets older state.

For each direction d in order 0 (A sends) then 1 (B sends), allocate D[d] data bytes followed by S[d] authentication slots of 4,165 bytes each. Recompute all ranges and the exact total using checked arithmetic. Reject any disagreement with the agreed [manifest](../provisioning/manifest.md), even between equal-sized regions. Use half-open intervals and pool-relative cursors. Represent the exclusive end 2^64 explicitly if reached. Never serialize it as zero.

| Protected state at one endpoint | Initial value | Monotonic rule while eligible |
| --- | --- | --- |
| Outbound next data offset x and next sequence s | (0, 0) | Commit both together. All data below x and slots below s are unavailable for new work, even if no byte escaped. Authentication byte cursor = 4,165 s. |
| Inbound verification attempts used u | 0 | Each verifier call requires a distinct committed debit. Remaining = agreed limit minus u. Never refund a failed or interrupted check. |
| Inbound spent map M | Empty | Append one sequence and its exact data interval together. No sequence or interval overlap. Keep every entry while eligible. |
| Lifecycle and storage revision | Fresh enrolled state | Never return a terminal binding to service. Never wrap or reuse a revision, including after compaction. |

These are different authorities. A exposes fresh output only in direction 0 and keeps receiver state for 1. B does the reverse. Neither side infers its counters from the peer. A receiver maximum cannot replace M. For example, after accepting sequence 7 at [32,35), an eligible sequence 6 at [29,32) may still arrive. Sequence 8 at [34,37) must fail before debit. Validate that the count of spent records never exceeds u or slot capacity.

## Commit and recovery rule

Assume a local serialized authority outside the copyable application and rollbackable storage. It alone can advance a protected, non-forking record for this device. The record selects one exact complete state image by device, generation and content, including the issuance ledger and all live bindings. In a software model it can retain a protected reference copy for equality. A counter, checksum or two ordinary replicas alone cannot establish this property. The record and the release path are explicit trust assumptions.

1. Admit work only from an exact match to a **committed** record. Check bounds, eligibility, storage space and revision headroom for the entire operation before starting. Serialize concurrent updates. Keep the current image intact.
2. Before changing the image, durably mark the authority **updating** for a unique successor of that exact predecessor. Disable other operations. Stage the entire successor separately, flush and check the complete readback, including predecessor identity and allowed state transition.
3. Atomically change the protected record from updating to committed for that exact successor. Only a confirmed commit permits the dependent operation. Reclaim superseded storage only after the switch. Interrupted cleanup cannot confer authority on an old image.
4. Boot with all outputs disabled. Discard volatile permissions, partial output, saved retries and pending verification results. Require a unique trusted current image, intact issuance history, correct local role and matching pools. Do not choose the newest readable copy, merge per-field maxima or fall back to a previous revision. A definitely unstarted ordinary update leaves the committed predecessor usable. An outstanding update, missing evidence or uncertain result halts service, including after another reset.

The authority must preserve a fail-closed inhibit independently of free image space for uncertain writes, loss or revocation. A timeout cannot clear that inhibit. Resume only after trusted reconciliation proves the exact current committed state, reconciles pending retirement decisions and excludes any surviving permission. Otherwise retire the affected material and reissue offline under trustworthy history. If the scope of damage is unknown, stop the whole device. Replacing a lost authority with an empty ledger cannot establish freshness.

## Ordering at the boundary

**Fresh send.** Validate the [v1](../../specs/communications/envelope.md) payload length n before reservation. Require 1 ≤ n ≤ 4,096, n ≤ D[d] − x and s < S[d]. Commit (x+n, s+1) before using the old [x,x+n) and slot s. The same protected component exclusively controls first release. Only the live transaction can release once, including through buffers and device interfaces. No copyable checked permission leaves it. Restart never resumes an emission from the committed cursors. This combines reservation and claim more conservatively than allowing durable pending work in [L2.3](live-results.md).

A partial release burns both allocations. Lost output and a lost receipt can look identical. Only an intact, already released saved frame may be retried byte for byte while eligible, without a new debit at the sender. A new send invalidates that saved copy on reservation. A restart loses it. A fresh retry spends a new range and slot.

**Receive.** Apply [A1.1](../../specs/authentication/acceptance.md) before touching the verifier. Check structural and local eligibility, replay, interval overlap, remaining attempts and room for another spent record. Commit u+1 before verifying. On success recheck eligibility, trust and freshness, then commit the updated M before decrypting. The last paid attempt can finish. A failed tag consumes only its debit. A committed record remains spent through a crash, decoding refusal, expiry or lost presentation. Never replay a pending display after reset.

**Higher layers.** The contract covers core state. A live profile with additional uniqueness requirements must also bind its own history to protected state or halt that profile after uncertainty. Examples include the next binary object ID and terminal IDs, and negotiation serials and pending agreements. Restoring correct core cursors alone cannot authorize a resumed application action.

## Fault cases for a software check

Use the ceremony fixture with 12 data bytes, two slots and three inbound attempts per direction. Total length is 16,684 bytes per copy. Start each row independently unless it states otherwise. Observations of fresh releases, verifier calls and presentations are external checks only. They never repair the ledger.

| Injection | Required observation or recovery |
| --- | --- |
| After only one pairing activation record | No traffic. Quarantine both copies. Replaying the earlier matching ready records cannot reactivate them. |
| Equal capacities but swapped directions, old pool generation under new batch, or a prior profile under the current ID | Reject the binding and halt affected use even if both cursors fit. |
| Full image store or last available revision insufficient for both receive commits | No new reservation or verification. Do not evict spent state. Retain existing debits and fail closed on pending retirement. |
| Torn update from (0,0) toward (3,1), including (3,0) or (0,1) | No output. Updating or inconsistent metadata halts. A readable predecessor alone cannot clear it. |
| Confirmed (3,1), then reset before output, during output or after a lost receipt | Both allocations stay consumed. On clean recovery the next three bytes use [3,6) and slot 1. Then six bytes remain but neither slot is free. Refuse further fresh sends. |
| Reserve all 12 data bytes in one send | One slot remains. Even one more byte fails. No cross-direction borrowing. |
| Stale complete (0,0) image restored after release, or different image with the committed revision number | The protected record must reject either image before use. Restoring the authority too defeats this assumption and is a required negative control. |
| Crash after confirmed debit, before verification or after a failed tag | u = 1, M empty. Two attempts remain. No presentation. A new verification needs a new debit. |
| Interrupted or uncertain debit or spent write, whether persisted or lost | Halt before the dependent verifier call or decryption. A known earlier debit remains charged. Do not retry by guessing which write landed. |
| Confirmed spend of sequence 0 at [0,3), then reset before display | u = 1 and M retains that entry. Refuse replay without debit. A stale copy missing the interval or resetting u must halt. |
| Three failed eligible checks | M remains empty. No fourth verification, even for a genuine record. A reset cannot replenish the budget. |
| Retired context restored from an active snapshot after reissue | Refuse before any release or verification. Preserve the new context independently only if its history is trustworthy. |

## Evidence boundary

Existing controls can be run from the repository root.

```sh
python3 -m experiments.lifecycle.search
python3 -m experiments.authentication.restart
python3 -m unittest discover -s tests -p test_manifest.py -v
```

The six-step search reports 0 fresh reuses with independent release and 176 with split check and action across 6,134 paths per mode. The receiver's deliberately trusted stale snapshot permits two displays. Its uncertain-write cases halt for both stored and lost outcomes. The manifest checks exercise metadata and handoff decisions only. None implements this storage authority.

[L3.4](../../docs/projects/lifecycle.md) still needs to exercise the table in software. L3.2 requires actual power interruption and release observations. L3.3 must investigate residual copies on the chosen medium. Logical retirement denies future authorized use. It cannot prove sanitization or recall a hidden copy.
