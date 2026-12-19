# B3.3 · Can a refill arrive before the reserve runs out?

Under the synthetic schedule below, two pairs using the file workload
need 112,078.15584 seconds per refill. The workshop can finish a batch
every two days, but the pairs have only one day of stock left when they
order. Voice fits both limits.

Run the [calculator](../../workloads/replenishment.py) and
[checks](../../tests/test_replenishment.py) offline.

```sh
python3 -m workloads.replenishment
python3 -m unittest discover -s tests -p test_replenishment.py -v
```

## One synchronized order

`replenish` models identical pairs with separate stocks. Each pair
reserves a fixed workload at the start of every period. Supply
`bytes_per_pair_period` as the sum of fresh data and authentication
bytes across directions for one pair. Include abandoned allocations.
Exclude wire overhead, saved retransmissions and duplicate custody
copies. Keep the underlying pools disjoint and size each to its own
demand. An aggregate free-space count cannot establish how many
complete periods remain.

Start fully stocked for S = `stock_periods` periods. Order when R =
`refill_at_periods` periods remain, immediately before the next
reservation. Keep unused stock. Each delivery adds S − R periods,
replacing only consumption. Initial provisioning, forced discard,
failed trips and emergency replacement are outside this cycle.

For P = `pairs`, C = `custody_copies` and T = `period_seconds`, the
workshop handles one batch at a time. All four stages run in sequence.

| Stage | Work per batch | Elapsed seconds |
| --- | --- | --- |
| Generate | Q = P × (S − R) × `bytes_per_pair_period` fresh B | 8Q / `entropy_bits_per_second` |
| Write copies | C × Q B on one writer, including both endpoints | C × Q / `copy_bytes_per_second` |
| Handle | One operator prepares each pair | P × `labour_seconds_per_pair` |
| Travel | One round trip per pair serves all its custodians | P × `trip_seconds_per_pair` |

Entropy rate means usable output after all conditioning and losses.
The writer holds no persistent source copy. Extra custody copies add
writes and exposure. The first two stages run unattended. The last
two sum to `labour_seconds` in person-seconds. Required trips and work
remain visible even if a rate is zero. Assume no parallelism or early
release. The batch becomes available to all pairs after the last return.

The sum of the four durations is `service_seconds`. At equality, delivery
precedes the next reservation or order. Both tests must pass for
`feasible` to hold.

- `meets_reserve` requires service within R × T seconds. A zero
  threshold leaves no lead time.
- `keeps_pace` requires service within (S − R) × T seconds between
  orders. A longer service time builds a queue even if the first
  delivery arrives on time.

For example, take one pair, three periods of stock, two in reserve,
one byte per second-long period, 16 usable bit/s, a 4 B/s writer and
zero handling and travel. Two copies take the service total to exactly
one second. A third takes it to 1.25 seconds. That meets the two-second
reserve but exceeds the one-second interval.

Use positive integer demand, pairs and stock, integer C ≥ 2 and
integer 0 ≤ R < S. Times and rates accept nonnegative integers or
`fractions.Fraction`, with T strictly positive. For example, pass
`Fraction(1, 2)` for half a second. The calculator rejects floats
and booleans. A zero rate gives `None` for the affected duration and
total service, and both checks fail.

## Hand checks and sensitivity

Use the [B2.2 daily counts](../../docs/media-workloads.md) with new
stocks sized for three complete days and a one-day reserve. Assume two
pairs, two copies each, 16,000,000 usable bit/s, 100,000,000 B/s,
300 seconds handling and 1,800 seconds travel per pair. Both batches
require two trips, 600 seconds handling and 3,600 seconds travel.
The reserve and interval are 86,400 and 172,800 seconds respectively.

File needs 10,106,208,000 + 41,758,290,000 = 51,864,498,000 B per
pair-day. Voice needs 2 × (17,299,200 + 750,533,000) = 1,535,664,400 B.
Multiply each by four for Q, then divide Q by 2,000,000 B/s and
2Q by 100,000,000 B/s. Add 4,200 seconds of labour.

| Workload | Fresh B | Copied B | Generate s | Copy s | Service s | Meets reserve | Keeps pace |
| --- | --- | --- | --- | --- | --- | --- | --- |
| File | 207,457,992,000 | 414,915,984,000 | 103,728.996 | 4,149.15984 | 112,078.15584 | No | Yes |
| Voice | 6,142,657,600 | 12,285,315,200 | 3,071.3288 | 122.853152 | 7,394.181952 | Yes | Yes |

Holding all other file inputs fixed leaves 86,400 − 4,149.15984 −
4,200 = 78,050.84016 seconds for generation. The exact lower bound
is 8 × 207,457,992,000 / 78,050.84016 usable bit/s. At integer rates
21,263,883 fails and 21,263,884 passes. Doubling the illustrative
rate to 32,000,000 cuts service to 60,213.65784 seconds. Even with
arbitrarily fast generation, copying and labour take 8,349.15984
seconds. A window that short admits no finite entropy rate.

These counts do not establish operational or media feasibility.
The B2.2 reverse voice stream still exceeds its loss target. The
exercise supplies no physical rate measurement, security evidence
or economic comparison. [B3.1](../../docs/projects/capacity.md#b3--estimate-field-costs)
still needs measured usable throughput.
