# B2.2 · Synthetic file, voice and video workload counts

[media.json](../workloads/media.json) defines one schema for three comparisons: a forward 10 GB file, one hour of two-way voice at 32 kbit/s per direction, and one hour of two-way video at 5 and 2 Mbit/s. All inputs are illustrative; none are observations or recommended settings.

```sh
python3 -m workloads.media
python3 -m unittest discover -s tests -p test_media_workloads.py -v
```

## Schema and assumptions

Each scenario contains two directions, `a_to_b` and `b_to_a`, with independent data and authentication pools. An active period repeats once per 86,400,000 ms day, without refilling or cover traffic. All bytes and bits use decimal units; time fields are integer milliseconds. For each direction:

- `duration_ms` and `coded_bits_per_second` give the daily active period and assumed coded payload rate (for a file, assumed transfer payload throughput). Both are zero for an inactive direction.
- `packet_interval_ms` specifies constant-size packetization. All fixtures use full packets. Packet count is duration divided by interval; payload size is rate times interval divided by 8,000. Both quotients must be exact integers.
- `padding_bytes_per_packet` and the shared `encrypted_framing_bytes_per_packet` are protected overhead. Each fresh frame consumes payload plus this overhead from the data pool. Public header and wire tag contribute to wire bytes, not the data pool.
- `initial_lost_packets`, `saved_retries`, `fresh_retries` and `abandoned_reservations` specify deterministic daily counts. Lost first sends still cost wire and pad. At most one retry is made per lost packet; each retry is assumed to arrive. Saved retries retransmit identical bytes; fresh retries cost both pools again. Abandoned reservations consume both pools, emit nothing and do not count as generated media packets.
- `deadline_ms` is a target (complete file transfer from start or individual packet from generation); `max_unrecovered_packets` is a loss rejection limit. There is no transport time trace, so only unrecovered counts, not deadline attainment, are scored.

The common illustrative envelope uses 37 public header bytes, a 16-byte wire tag and 8 protected framing bytes. The data cost includes padding where specified. For comparison, give each new authentication slot the 4,165-byte cost from [A1.2](../research/authentication/bounds.md) and cap protected size at 4,096 bytes. These are assumptions borrowed from the text budgeting case, not an assertion that its wire format accepts binary payloads or its forgery argument applies to a new media protocol. The [earlier voice estimate](capacity.md#example-with-two-directions-and-overhead) used a different illustrative secret cost. No authentication is performed here.

Let N be generated packets, R fresh retries, S saved retries and U abandoned reservations. Then fresh transmissions = N + R, wire transmissions = N + R + S, and consumed slots = N + R + U. Multiply wire transmissions by protected size plus 37 + 16 for wire bytes, consumed slots by protected size for data bytes, and consumed slots by 4,165 for authentication bytes. Original loss less both retry counts gives residual loss under the assumption that repeat attempts arrive. The model independently maps fresh payload, protected framing, padding, fresh authentication and abandoned reservations into [capacity.Direction](../capacity.py); it does not charge cover or public header/tag bytes to the data pool.

## Daily results

| Scenario/direction | Original packets | Fresh frames | Wire frames | Data secret B | Auth secret B | Wire B | Unrecovered packets |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| File A→B | 10,000,000 | 10,025,000 | 10,100,000 | 10,106,208,000 | 41,758,290,000 | 10,716,100,000 | 0 |
| File B→A | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Voice A→B | 180,000 | 180,000 | 180,000 | 17,299,200 | 750,533,000 | 26,820,000 | 1,800 |
| Voice B→A | 180,000 | 180,000 | 180,000 | 17,299,200 | 750,533,000 | 26,820,000 | 3,600 |
| Video A→B | 1,800,000 | 1,801,000 | 1,804,000 | 2,266,287,000 | 7,503,247,500 | 2,365,044,000 | 14,000 |
| Video B→A | 1,800,000 | 1,800,000 | 1,802,000 | 914,654,000 | 7,499,082,500 | 1,010,922,000 | 16,000 |

Separate 400 GB data and 50 GB authentication pools per direction (900 GB total allocated across the pair) support 1 complete file day, 66 voice days or 6 video days under these counts. For all three profiles the illustrative authentication pool is the first limiting pool. The unused reverse file pools cannot extend forward capacity. Increasing only public header bytes would affect throughput but not these pool counts under the explicit cost assumption.

Voice assumes no retries and a 150 ms target with at most 1% unrecovered packets per direction. Reverse voice has 2% unrecovered packets and fails that loss limit. File requires complete recovery and assumes a four-hour deadline; video budgets at most 1% unrecovered packets and a 300 ms packet deadline. File and video meet their count-based loss targets; deadlines remain untested. In a lost-packet control, changing one saved retry to a fresh retry leaves wire bytes unchanged but consumes another protected packet's data bytes and another authentication slot. Abandonment similarly changes secret consumption without changing wire traffic.

The profiles are reusable count fixtures, not packet traces. They exclude feedback/acknowledgment traffic (even the file's repeat triggers are assumed), retry loss or timing, congestion, latency and jitter, FEC, codec fidelity, variable packet sizes, scheduling of overlaps and real protocol/physical-device overhead. A later transport experiment must model those explicitly, including control traffic in its own directions. Counts alone cannot establish that a device, deadline or media quality goal is feasible.
