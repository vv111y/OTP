# L3.4 · What a restart can lose

Restoring one stale image stopped the protected model. When the same restore
also reset its authority, the observer saw the same three data positions
released twice, slot 0 used twice, two verifier calls both charged as debit 1
and two presentations of inbound sequence 0.

Run from the repository root.

```sh
python3 -m experiments.lifecycle.storage_faults
python3 -m unittest discover -s tests -p test_storage_faults.py -v
python3 -m unittest discover -s tests -p test_manifest.py -v
```

## Reproduce the comparison

The [model](../../experiments/lifecycle/storage_faults.py) builds one endpoint
of the [dummy pairing](../provisioning/manifest.md) with 12 data bytes, two
slots and three attempts per direction. Both runs snapshot the unused image,
send three bytes, accept a three-byte inbound packet, restore the snapshot,
restart and repeat. The observer records events even if the caller gets no
receipt. It never authorizes a transition. Each row uses a fresh fixture.

| Authority on restart | Fresh outbound releases (slot, half-open bytes) | Inbound debits at verifier calls | Displays |
| --- | --- | --- | --- |
| Protected | 0 [0,3) | 1 | 0 |
| Rollbackable control | 0 [0,3) twice | 1 twice | 0 twice |

Display entries are sequence numbers. The [checks](../../tests/test_storage_faults.py)
also read the committed image at each boundary, including the empty spent map
at the first verifier call. Verification uses the [receiver](../../experiments/authentication/receiver.py)
with a supplied verdict and synthetic plaintext. A successful last attempt
can finish. An out-of-order nonoverlapping frame can still fill a gap.

## Fault surface

`Store.image` is the restorable copy. `Store.pool` is an independently
replaceable label for the loaded block, including generation, role and manifest.
Assign a stale or mixed value to either and call `restart()`. An independent
record selects an exact image, including field types. Equal numerical values
with incompatible types fail. Issuance history survives retirement and
replacement. Activation of just one side followed by interruption leaves the
batch quarantined. The comparison assumes a nonforking record, trusted pool
labels, atomic selection and a separate persistent inhibit, as required by
[L3.1](storage.md).

A send has one reservation write. Receive has separate `debit` and `spend`
writes. The table shows what survives for the affected transition.

| Injection | Selected state | Next use |
| --- | --- | --- |
| BEFORE | Predecessor | Allowed if otherwise eligible |
| DATA_ONLY or SLOT_ONLY on a send | Predecessor plus a torn staging copy (3,0) or (0,1) and outstanding update | Halt |
| LOST | Predecessor, outstanding update, no successor | Halt |
| STORED | Successor, but confirmation uncertain | Halt |
| AFTER | Confirmed successor, dependent action lost | Resume from successor |
| OK | Confirmed successor | Proceed |

All six uncertain combinations (three writes × lost or stored) halt across
two more resets. Neither uncertain debit permits verification. An uncertain
spend leaves the prior debit charged and no display. A confirmed spend cut
before display suppresses replay without another debit. No reset resumes a
pending call or emission. The model keeps no saved retry.

For a three-byte send, `cut_after` of 0, 1 or 3 releases nothing, one byte
or the complete payload without receipt. Each burns the same reservation.
The next send uses [3,6) and slot 1. Six bytes then remain unusable.
A single twelve-byte reservation instead leaves one unusable slot.
A full store refuses new work without dropping history. Pending retirement
while full inhibits service even after space returns. One remaining revision
can fund a send but cannot begin a two-write receive.

The fixture serializes calls with a passive, non-reentrant observer. It models
one current binding per local authority and assumes trusted handoff, reissue
and retirement transitions. It exercises no real material, tag computation,
device I/O, clock or on-disk format. Physical power cuts and media residue
still require L3.2 and L3.3.
