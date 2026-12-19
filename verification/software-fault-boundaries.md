# V2.4 · Independent handoff and restart checks

Restoring a stale image halted the protected model. Restoring its authority
as well repeated slot 1, bytes [2,6), verifier debit 2 and display 1.
All four [checks](../tests/test_software_fault_boundaries.py) matched the
expected decisions on Python 3.12.16 at
[revision dfb4583](https://github.com/vv111y/OTP/commit/dfb4583946ce3363555c601739492d05e24544fdf6eaf808cad86b47357e8403).
The evaluator did not author either model. All 192 isolated input files
matched the blob IDs of tree
`053500312e81487aef2c68924fdbaf881d7279279a9c535490370b4b9747d796`.
Only the test driver came from the later checkout.

```sh
set -eu
base=$(mktemp -d)
trap 'rm -rf "$base"' EXIT
git archive dfb4583946ce3363555c601739492d05e24544fdf6eaf808cad86b47357e8403 | tar -x -C "$base"
PYTHONPATH="$base" python3 -B -S tests/test_software_fault_boundaries.py -v
python3 -m unittest discover -s tests -p test_software_fault_boundaries.py -v
```

## Provisioning and recovery

The driver supplies the [E3.1 layout](../research/provisioning/ceremony.md)
directly. Directions 0 and 1 have ten data bytes each, two and three
4,165-byte slots and four and two inbound attempts respectively. Each copy
totals 20,845 bytes. B sends in direction 1. The driver packs
[v1 records](../specs/communications/envelope.md) for direction 0 with
placeholder bytes and supplied verdicts. Expected states and events use
no model layout, packet or replay helper.

The [E3.3 ledger](../experiments/provisioning/manifest.py) quarantined a
refill when B swapped the two data ranges. A corrected reissue failed.
Fresh IDs worked and the old context failed. Separately, interrupting after
A's activation quarantined the pair. B could neither complete activation
nor send or receive after two resets.

For the [L3.1 restart rule](../research/lifecycle/storage.md), B reserves two
bytes but releases only [0,1). A failed check costs debit 1. Save this
revision 2 image. B next releases [2,6) in slot 1, pays debit 2 and
displays sequence 1 at [3,5). These three writes give revision 5.
After each restore request four fresh bytes, replay sequence 1 and fill
the gap with sequence 0 at [0,3).

| Restart input | Further releases | Further verifier debits | Further displays | Final protected revision |
| --- | --- | --- | --- | --- |
| Current image | Slot 2 [6,10) | 3 | 0 | 8 |
| Saved revision 2 | None | None | None | 5 |
| Revision 5 with revision 2's empty spent map | None | None | None | 5 |
| Revision 2 and rollbackable authority | Slot 1 [2,6) | 2, 3 | 1, 0 | 7 |

After either mismatch, restoring the correct image and restarting twice
left service inhibited. The ledger still said active.

## Uncertain writes and observation

Starting independently at revision 2, the [L3.4 model](../experiments/lifecycle/storage_faults.py)
halted through two resets for each lost or stored but unconfirmed write.
Lost writes left an outstanding update. Stored writes selected the successor.
No trial produced further output or display.

| Uncertain write | Lost | Stored | Additional verifier calls |
| --- | --- | --- | --- |
| Reservation | Offset 2, next slot 1 | Offset 6, next slot 2 | None |
| Debit | One charged | Two charged | None |
| Spend | Two charged, empty spent map | Two charged, sequence 1 spent at [3,5) | One at debit 2 |

Each restart row ran with a silent callback, an external event log, a
callback returning true and one returning false. In the last run the driver
replaced the log with a fictitious debit of 999 before restart. The callback
receives only immutable tuples of labels and integers. All four runs agreed
on decisions, final image, authority and issuance status. Only the driver
injects faults. The log cannot repair the state or prevent repeats in
these serialized trials.

This assumes passive, non-reentrant callbacks, truthful handoff reports
and a nonforking protected authority. Python provides no isolation from
arbitrary callback code. Hidden copies, actual tags, physical handoff
(E3.2), power cuts (L3.2), erasure (L3.3) and the integrated V2.2 campaign
remain outside this check.
