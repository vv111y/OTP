# C3.5 · Synthetic voice replay

Run `python3 -m experiments.communications.media_voice` and
`python3 -m unittest discover -s tests -p test_media_voice.py -v`.

The [B2.2 voice workload](../../workloads/media.json) generates one packet every
20 ms for an hour in each direction. Each 32 kbit/s stream carries 80 bytes
per packet plus 8 padding bytes. Replace the illustrative B2.2 framing with
one [C3.1](files.md) binary/1 object per packet. Its 64-byte inner header and
120 canonical base64 bytes consume 184 data bytes. Each fresh reservation
also consumes 4,165 authentication bytes. The public header and tag add 53
wire bytes. A focused test compares these costs to a synthetic file exchange.

| Direction | Lost | Late | Deadline misses | Overtakers | Peak jitter | Within loss limit |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| A to B | 1,800 | 180 | 1,980 | 1,260 | 111 ms | Yes |
| B to A | 3,600 | 180 | 3,780 | 1,260 | 111 ms | No |

Each direction emits 180,000 records with no retries. Including 200 abandoned
reservations, each spends 33,156,800 data and 750,533,000 authentication bytes
from separate 400 GB and 50 GB pools and sends 42,660,000 wire bytes. Neither
pool runs out. The 1,800-packet B2.2 loss limit excludes late arrivals.
Even the forward stream misses more than 1% of its deadlines.

## Replay rules

- Distribute losses evenly wherever the cumulative integer share increases.
  In every block of 1,000 originals, indices 0, 2 and 4 have 90, 150 and
  151 ms delay. Other arrivals take 40 ms. The deadline includes 150 ms.
- [Replay](../../experiments/communications/media_voice.py) streams up to
  2,000,000 fixed-size one-chunk objects per direction in generation order.
  Each packet gives integer generation and effective arrival times in ms.
  A missing arrival means loss. A saved or fresh repeat means the first
  transmission was lost and the repeat would arrive at the stated time.
  Reservations are charged in source order, including any repeat before the
  next packet. Saved repeats charge only wire bytes. An unaffordable
  abandonment prefix invalidates the scenario.
- First depletion is the generation time of the first unaffordable original
  or fresh repeat. A refused repeat preserves the original's costs. A budget
  drop counts once, separately from unrecovered network drops. Both plus
  late arrivals count as deadline misses. The one-byte-short tests for each
  pool allow one abandonment and one send, then refuse three at and after
  20 ms. The constant-delay control delivers all ten exactly on deadline.
- Count one verification attempt per arrival, including late packets. Count
  an overtaker when its arrival precedes any earlier generated arrival.
  Peak jitter is the maximum absolute difference in delay between successive
  received packets in source order, skipping drops.

This is a constant-state cost and timing simulation. It assumes sufficient
receiver IDs and attempts beyond the small file fixture defaults. It does
not process a full stream of tags or simulate playout, control signaling,
trigger timing, codec performance or a real network.
