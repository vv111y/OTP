# Project state · 2026-12-18

**Experiment 01 completed in simulation. Experiment 02 is ready. No design has been cleared for operational use.**

## Result

With a counter stored in a sender backup, restoring that backup can release the same interval twice. In the comparison model, the sender and all its copies use one ledger that never goes backwards. A crash after a committed reservation wastes capacity. A crash after output can still cause duplicate delivery on retry even when positions differ.

Run `python3 allocation.py` to see the same sequence with both designs. The backup was made before any send. Each request needs three positions.

| Event | Local counter in backup | Independent ledger |
| --- | --- | --- |
| First output | [0, 3) | [0, 3) |
| Restore backup and retry | **[0, 3) reused** | [3, 6) |
| Crash after reserving | [3, 6) discarded | [6, 9) discarded |
| Retry | [6, 9) | [9, 12) |

## Verification

Run `python3 -m unittest discover -s tests -v`. The initial seven tests include these checks.

- Enumerate 4,096 four-event schedules over save, restore, clone, send, peer send and three crash points. At each of 16,384 steps, compare the independent ledger cursor and output to expected values and check the released intervals. The modeled capacity is six positions. Sender requests consume two and peer requests consume one.
- Run 64 reservations across two cloned senders using a thread pool. This exercises contention without exhaustively exploring thread interleavings.
- Check exhaustion, invalid inputs, unavailability and retry after interruption.
- Require the observer to catch reuse after rolling back either the local counter or the independent ledger itself. Both are deliberate negative controls.

## Trusted assumptions

The lock in `Ledger.reserve` serializes cursor changes in one Python process. The assignment to `cursor` stands in for a successful durable commit before output. Choosing which Python object survives a restore models durability. No disk or secure element is involved. The observer keeps all released intervals across restores and cannot influence the allocator. All snapshots occur between calls and carry no live reservation.

## Next Codex task

Read [experiment 02](docs/02-live-snapshot.md) and implement its bounded model in separate files. Preserve the experiment 01 controls. Run the full test suite, give minimal failing traces, explain all new assumptions and update this file. Keep all inputs synthetic.
