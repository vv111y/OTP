# B2.3 · What changes when packets use binary/1?

For the same 10 GB file and the same packet schedule, encoding adds
3,930,192,000 data bytes. Authentication consumption stays fixed because
every original packet still fits one record. Repacking the entire file as
one object changes the number of records and the loss model.

Run the [calculator](../../workloads/encoded.py) and [checks](../../tests/test_encoded_workloads.py)
offline. The calculator compares its totals with both directions of the
full [C3.2 replays](../communications/media.md).

```sh
python3 -m workloads.encoded
python3 -m unittest discover -s tests -p test_encoded_workloads.py -v
```

## Same packets, different encoding

Keep the [B2.2 inputs](../../workloads/media.json), including original
sizes, losses, saved and fresh retries, padding and abandoned reservations.
For the file this counts ten million independent 1,000-byte objects.
It prices transport of those bytes. Ordering the objects and confirming
an entire file would require additional application logic.

Replace the [original eight framing bytes](../../docs/media-workloads.md)
with the [binary/1](../../specs/communications/binary-profile.md) inner
header and base64 body. For n bytes including padding, the protected
length is 64 + 4 × ceil(n / 3). A fresh reservation spends that length
and one 4,165-byte authentication slot. A saved retry spends neither.
Each transmission adds 53 public bytes to the protected length. Lost
transmissions count in full. Abandoned reservations use both pools and
send nothing.

| Daily direction | Original bytes with padding | Protected B before → after | Slots spent | Wire records |
| --- | ---: | ---: | ---: | ---: |
| File A→B | 1,000 | 1,008 → 1,400 | 10,026,000 | 10,100,000 |
| Voice each way | 80 + 8 | 96 → 184 | 180,200 | 180,000 |
| Video A→B | 1,250 | 1,258 → 1,732 | 1,801,500 | 1,804,000 |
| Video B→A | 500 | 508 → 732 | 1,800,500 | 1,802,000 |

| Daily direction | B2.2 data B | Encoded data B | Auth B in either case | B2.2 wire B | Encoded wire B |
| --- | ---: | ---: | ---: | ---: | ---: |
| File A→B | 10,106,208,000 | 14,036,400,000 | 41,758,290,000 | 10,716,100,000 | 14,675,300,000 |
| File B→A | 0 | 0 | 0 | 0 | 0 |
| Voice each way | 17,299,200 | 33,156,800 | 750,533,000 | 26,820,000 | 42,660,000 |
| Video A→B | 2,266,287,000 | 3,120,198,000 | 7,503,247,500 | 2,365,044,000 | 3,220,140,000 |
| Video B→A | 914,654,000 | 1,317,966,000 | 7,499,082,500 | 1,010,922,000 | 1,414,570,000 |

For example, 100,000 first file sends are lost. Of their repeats, 75,000
use saved bytes and 25,000 require fresh material. Another 1,000 allocations
are abandoned. The extra 392 protected bytes cost 392 × 10,026,000 data
bytes and 392 × 10,100,000 wire bytes. The [file witness](../communications/files.md)
retains only the most recent saved frame. Recovery of every loss in time
to make that retry is an assumption.

With 400 GB data and 50 GB authentication per direction, take the minimum
whole-day quotient across the separate nonzero demands. Authentication
still limits service to one file day, 66 voice days or six video days.
The reverse voice stream still exceeds its loss limit. The 301 ms video
retry case still misses 18,000 deadlines each way. Pool capacity alone
cannot establish timely delivery.

## Maximum packing, separate sensitivity

A single object of L bytes needs K = max(1, ceil(L / 3,024)) records.
The first K − 1 cost 4,096 protected bytes each. Round the final body
up to a whole base64 quartet and include its own 64-byte header. The
empty object costs 64 bytes. At 3,024 and 3,025 bytes the protected
totals are 4,096 and 4,164 respectively. The extra byte also costs
a second slot.

For L = 10,000,000,000 the last chunk is 928 bytes, or 1,304 protected
bytes, after 3,306,878 full chunks. With **no** losses, retries or
abandonment, 3,306,879 slots cost 13,773,151,035 authentication bytes.
Data totals 13,544,973,592 bytes including 211,640,256 header bytes.
Wire totals 13,720,238,179 bytes. Charging a full final record would
overstate data by 2,792 bytes. Compare against ten million separately
encoded objects without faults at 14,000,000,000 data and 41,650,000,000
authentication bytes. The original lost-packet count has no automatic
mapping to the new chunk boundaries.

## Controls outside the matched totals

**Cancellation.** In a separate 3,025-byte trial, transmit only the first
chunk, then a fresh cancellation. The sender spends 4,096 + 64 = 4,160
data bytes and 8,330 authentication bytes. Wire cost is 4,149 + 117 =
4,266 bytes. An unchanged saved cancellation adds 117 wire bytes only.
A received cancellation ends pending assembly. Loss can leave the object
pending, and a late cancellation cannot recall a completed delivery.

**Feedback sensitivity.** Assume one fresh 16-byte binary object in the
opposite direction per requested retry, saved or fresh. This is an
illustrative size and cadence. The test sends an inert object, with no
feedback semantics. Each costs 88 data, 4,165 authentication and 141 wire
bytes. Add the following to the corresponding direction above. Assume
no losses of these controls, no positive acknowledgments and no other
signaling.

| Direction carrying feedback | Controls | Extra data B | Extra auth B | Extra wire B |
| --- | ---: | ---: | ---: | ---: |
| File B→A | 100,000 | 8,800,000 | 416,500,000 | 14,100,000 |
| Video A→B | 2,000 | 176,000 | 8,330,000 | 282,000 |
| Video B→A | 4,000 | 352,000 | 16,660,000 | 564,000 |

Voice and forward file feedback are zero under this rule. Each eligible
first arrival also needs a receiver verification attempt. No feedback
protocol, retry scheduling or response timing has been demonstrated.

All large counts assume enough IDs, verification attempts, staging and
retained history. The default reference limits of 1 MiB per object and
256 retained IDs cannot serve the single 10 GB object or the complete
packet schedules respectively. Only small synthetic records traverse the
actual two-process file path here. No measured throughput, quality of
service, durable storage or field lifetime follows.
