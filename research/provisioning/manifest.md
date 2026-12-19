# E3.3 · Dummy handoff validation

Run `python3 -m unittest discover -s tests -p test_manifest.py -v` from the repository root. The [checks](../../tests/test_manifest.py) supply only public metadata to the [ledger](../../experiments/provisioning/manifest.py). There is no input for secret material.

## Contract

Use one serialized ledger for the entire issuance history. The trusted caller supplies an independent ordered A/B inventory, an agreed immutable manifest, and the local report and role of each endpoint. The [ceremony](ceremony.md) still requires external checks of identity, lock state, custody, source clearance and all prior histories. A policy label identifies the agreed eligibility and expiry rules. The validator compares labels without implementing clocks or enforcing expiry. Recognized profile names describe bindings only. Support on the actual peers is a provisioning assumption.

- Validate both expected and reported layouts against the [C2.3 partition order](../../reference/communications/interop.py). Offsets are half-open block coordinates. Counts use the reference directional limits. Totals use exact integer arithmetic with no allocation of the declared bytes.
- Reserve fresh batch and context IDs before staging. Missing synthetic source approval burns both. A ready record attests a complete successful comparison of all loaded slices, local confirmation and initialized protected state. Neither device becomes active until both distinct ready records and both activation records with cleared staging exist. These are trusted events, not evidence of hardware writes.
- Record an interrupted handoff with `interrupt(batch)`, including an incomplete final check. Unfinished staging cannot authorize use. A failed ready or activation check quarantines the batch. Repeated issuance or a stale ready report also blocks the already issued IDs it names. This conservative model permanently retires conflicting active bindings.
- [L3.4](../lifecycle/storage-faults.md) uses `retire(batch)` to close an active batch before replacement. The ledger rejects retirement of an unissued, unfinished or already closed batch.
- `lose(device)` represents notification of loss. It retires active batches, quarantines unfinished ones on that device and blocks that device ID. Reissue needs a verified replacement and fresh IDs. No transition revives a terminal batch. The ledger cannot reach a missing device or force notification.

## Observations and limits

The matching fixture activates after the second activation record. Each device accounts for 16,684 bytes across four regions. A separate asymmetric refill with 4,168 bytes leaves the prior context active. Exchanging equal-sized data regions or changing direction or purpose fails even at unchanged total length. Interruptions at reservation, either ready step or first activation never permit completion. Losing the second device retires the live batch and quarantines its staged successor.

These outcomes assume a trusted interlock and truthful events. A hidden third copy or relabelled old material can produce identical reports. A copied data pool exposes corresponding traffic, copied authentication material undermines attribution and a separate emitter can defeat exclusive allocation. Recreating or rolling back this in-memory ledger loses its protection. No physical drill, storage durability, transfer, erasure or human evidence is claimed.
