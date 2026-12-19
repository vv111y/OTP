# C3.1 · Binary file transport

Run from the repository root with public synthetic inputs.

```sh
python3 -m experiments.communications.files
python3 -m unittest discover -s tests -p test_files.py -v
```

The [file experiment](../../experiments/communications/files.py) implements the [binary/1 profile](../../specs/communications/binary-profile.md). It reuses the [two child processes](interop.md), actual reference tag operations and unchanged v1 envelope. Use `with file_pair(context, material, limits=Limits()) as (a, b)` with a fresh [Context](../../reference/communications/message.py) explicitly assigned to binary/1. Both directions share the profile, with distinct material, ledgers and object IDs. Offline agreement, context uniqueness across runs and trustworthy serialized endpoints are assumptions.

## Transfer

- The trusted local driver calls `a.start(data)` with immutable bytes. This assigns the next directional object ID, starting at zero. Starting another source retires access to the previous source without sending cancellation. The driver can still deliver outstanding wire records.
- Call `a.send(index)` for a fresh allocation, even on a repeated chunk. `a.retry()` returns only the latest saved wire frame unchanged. `a.cancel()` sends a fresh cancellation and ends local source access. Loss may leave an incomplete object indefinitely. There is no return channel or automatic retransmission.
- Only the raw record goes to `b.receive(record)`. Within the receiving child, core acceptance and spend precede parsing. Invalid inner syntax retains debit and spend. No partial object crosses the test pipe. On completion only, the child sends the inert bytes as hex inside the local result and the driver returns them as `Delivery.content`. Empty bytes are distinct from absent content. Never interpret a filename or write to disk.
- `state()` returns child PID, outbound usage and inbound snapshot. `assembly()` returns parser calls, staged byte count, pending and terminal counts. The experiment uses these observations only for checks.

A receiver limits object length, total staged content bytes, concurrent pending objects and lifetime IDs. Defaults are 1 MiB, 1 MiB, 8 and 256 respectively. Output copies and metadata are additional memory. Staging uses only validated chunks. A new object exceeding the per-object or absolute staging limit, or with no free pending slot, is permanently refused. Temporary aggregate pressure preserves pending objects and their fixed lengths. A fresh retry can succeed when space returns. Cancellation, conflict and completion retain terminal IDs. If a new ID cannot be tracked, the local child halts further reception and outbound releases. An independent remote peer receives no such signal.

## Reproduced cases

The demo sends 3,025 bytes as 3,024 and 1. The tail arrives first, followed by a saved replay and then the head. Only the last arrival releases the complete bytes. Two attempts cover 4,164 protected bytes and two authentication slots (8,330 bytes). Wire traffic is 4,149 + 121 + 121 = 4,391 bytes, including the replay.

The [tests](../../tests/test_files.py) also send 6,144 bytes in three chunks. The middle record goes missing. A fresh duplicate of the first adds no staged bytes. A fresh middle finishes reconstruction, and delayed delivery of the original middle cannot release again. Five fresh records consume 16,576 data bytes and 20,825 authentication bytes. Five accepted core deliveries leave seven attempts out of twelve. Other controls include bidirectional ID zero, cancellation before data, conflicting content, missing capacity, noncanonical padding, malformed headers and altered tags. The larger [media workload](../../docs/media-workloads.md) is an accounting scenario only. No persistent storage, crash recovery, measured transfer rate or production assurance is demonstrated.
