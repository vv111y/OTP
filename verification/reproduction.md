# V1.1 · Reproducing allocation and capacity

Both programs matched the [L1 trace](../PROJECT_STATE.md) and [B1 estimates](../docs/capacity.md). No discrepancies appeared in this run. All inputs were synthetic.

## Clean checkout

Run from the repository root at revision `75d8cd63beab9d4d54aea2489b88d9a24ac4ea908c8c096283e6b9723f12a36c`. The status command printed nothing. Python 3.12.16 used only the standard library.

```sh
git rev-parse HEAD
git status --porcelain
python3 --version
python3 roadmap.py V1.1
python3 allocation.py
python3 capacity.py
python3 roadmap.py --check
python3 -m unittest discover -s tests -v
```

At this revision V1.1 was ready, with L1.2 and B1.2 done. The roadmap check passed and all 24 tests passed.

## Allocation

Restoring the initial backup should repeat `[0, 3)` locally and advance to `[3, 6)` with the surviving ledger. Losing a reservation should advance the cursor without adding an output. The program printed the cumulative release history.

```text
local        send                cursor= 3  output=[(0, 3)]
local        restore and retry   cursor= 3  output=[(0, 3), (0, 3)]
local        lose reservation    cursor= 6  output=[(0, 3), (0, 3)]
local        retry               cursor= 9  output=[(0, 3), (0, 3), (6, 9)]
independent  send                cursor= 3  output=[(0, 3)]
independent  restore and retry   cursor= 6  output=[(0, 3), (3, 6)]
independent  lose reservation    cursor= 9  output=[(0, 3), (3, 6)]
independent  retry               cursor=12  output=[(0, 3), (3, 6), (9, 12)]
```

The [allocation tests](../tests/test_allocation.py) checked 4,096 four-event schedules and 64 reservations across two clones. Both negative controls passed because the observer detected overlap at position 0 after local rollback and at 2 after rollback of the authority itself. Its history survives both restores and has no role in reservation.

L1 takes snapshots between calls. A lock serializes reservations in one process, and a cursor assignment models a durable commit. These checks cannot establish physical persistence, safe live copying or exactly-once delivery after a lost acknowledgement.

## Capacity

For the ideal one-way cases, expect `10**12 // daily_payload_bytes` full days. For two-way voice, the smaller authentication pool should limit service in both directions.

```text
Ideal one-way workload                B/day     Full days
100 messages of 1 kB                100,000    10,000,000
10 MB of text                    10,000,000       100,000
1 h voice at 32 kbit/s           14,400,000        69,444
1 h video at 5 Mbit/s         2,250,000,000           444
10 GB file transfer          10,000,000,000           100
Voice per direction per day: 19,200,000 data B and 3,200,000 authentication B
Two-way voice with 900 GB usable: 15,625 full days
```

Independent check from the workload, per direction, using decimal GB and no calculator imports.

```python
n = 3600*1000//20 + 18_000 + 2_000
b = 32000*20//8000 + 8 + 8
d, a = 400*10**9, 50*10**9
print(n, b, n*b, n*16, d//(n*b), a//(n*16))
for days in (15625, 15626):
    print(days, d - days*n*b, a - days*n*16)
```

The hour of 20 ms packets, cover and discarded reservations total 200,000 reservations daily. Each costs 96 data bytes and 16 authentication bytes. Data alone supports 20,833 days. After 15,625 days each direction has 100 GB of data and zero authentication bytes left. One more full day would require another 3,200,000 authentication bytes per direction.

This assumes steady demand, distinct pools and no refills. The arithmetic tests neither traffic variability nor the security of the authentication scheme. It gives no measurement of entropy supply or storage lifetime.
