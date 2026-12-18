# B1 · How long does one terabyte last?

At 10 GB of new files per day, a 1 TB pad lasts **100 full days** even before overhead. At 100 short messages per day, the same ideal calculation gives 10 million days. A device needs a workload estimate before a storage target makes sense.

Run [the calculator](../capacity.py) offline with Python 3.11 or later.

```sh
python3 capacity.py
python3 -m unittest discover -s tests -p 'test_capacity.py' -v
```

## Ideal payload limits

Assume one direction, one fresh pad byte per payload byte and the full 1 TB available for data. Two identical copies at the endpoints provide 1 TB of shared material in total. All units are decimal. Divide bit rate by eight and multiply by 3,600 seconds for each hour of media.

| Repeated daily workload | Payload bytes per day | Full days per 1 TB |
| --- | ---: | ---: |
| 100 messages, 1 kB each | 100,000 | 10,000,000 |
| 10 MB of text | 10,000,000 | 100,000 |
| One hour of voice at 32 kbit/s | 14,400,000 | 69,444 |
| One hour of video at 5 Mbit/s | 2,250,000,000 | 444 |
| 10 GB of file transfers | 10,000,000,000 | 100 |

These are arithmetic upper bounds for the stated workloads. They say nothing about media longevity, safe retention periods, entropy production, secure exchange or device reliability.

## Example with two directions and overhead

Suppose 100 GB of a nominal terabyte is unavailable. Divide the remaining 900 GB equally between directions. Give each direction 400 GB of data material and 50 GB of separate authentication material. The following synthetic assumptions illustrate how a small pool can determine the refill date.

Each direction carries one hour of voice daily. A 20 ms interval at 32 kbit/s carries 80 bytes of audio. Add 8 encrypted framing bytes and 8 padding bytes per audio packet. Budget 18,000 additional cover packets and discard 2,000 entire reservations daily. Assume every reservation consumes 16 fresh authentication bytes. These numbers specify an accounting example, with no claim about the security of any tag or protocol.

| Cost per direction per day | Data bytes | Authentication bytes |
| --- | ---: | ---: |
| Audio in 180,000 packets | 14,400,000 | 2,880,000 |
| Encrypted framing | 1,440,000 | 0 |
| Padding | 1,440,000 | 0 |
| Cover packets | 1,728,000 | 288,000 |
| Discarded reservations | 192,000 | 32,000 |
| **Total** | **19,200,000** | **3,200,000** |

Data supports 20,833 complete days. Authentication material runs out after **15,625 complete days**, leaving 100 GB of data material in each direction. Treating all 900 GB as interchangeable would overstate service life.

## Text profiles across a refill cycle

The [text profiles](../workloads/messages.json) specify limits per direction. A team message to three peers costs three fresh frames. The table totals **all used directions** over one cycle and counts shared material once across the two endpoints. The emergency cycle includes 364 idle days.

| Profile | Active days | Directions | Frames | Data bytes | Authentication bytes at A1.2 cost | Wire bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Personal | 60 | 2 | 1,440 | 249,600 | 5,997,600 | 325,920 |
| Small team | 14 | 12 | 840 | 602,112 | 3,498,600 | 646,632 |
| Emergency | 1 | 3 | 12 | 1,800 | 49,980 | 2,436 |

Multiply each profile's daily pairwise payload and frame count by its active days. Each frame adds 53 wire bytes to its payload. The [A1.2 design](../research/authentication/bounds.md) would consume 4,165 secret bytes per fresh slot, even though the public tag occupies 16 bytes. This estimate excludes unused reserves and is separate from the illustrative voice debit above.

Run `python3 -m unittest discover -s tests -p test_profile_receiver.py -v` for the [codec and receiver checks](../tests/test_profile_receiver.py). Each direction gets one verification attempt per expected frame for this trial. The profiles leave that budget open.

For a single station, four genuine messages fit in eight slots and 1,024 data bytes. Insert one invalid tag before the first message. The check consumes an attempt. After three 120-byte alerts, the receiver has recorded three sequences and 360 bytes. It refuses the 240-byte follow-up at zero attempts. In a separate run with five attempts from the start, the same traffic yields all four displays. Additional invalid checks can exhaust any finite budget. These synthetic checks assume reliable memory and exercise no transport, delivery deadlines or real authentication.

## Reusing the model

Each `Direction` describes a separate set of pools. Supply two capacities in bytes and the daily byte counts in each category. Charge cover packets at their full protected size. Count fresh authentication material for all emitted packets, then count abandoned data and authentication reservations separately. A retransmission of unchanged stored bytes consumes no new pad in this model. Charge a newly protected retry in full.

`complete_days(usable, *directions)` checks the assigned capacities against the usable total, then takes the minimum whole-day quotient across all pools with demand. Zero demand everywhere returns `None`. A missing pool with positive demand gives zero full days. Pools cannot borrow from each other. The caller must ensure the underlying material is distinct.

The calculator assumes steady daily demand, with no refills or reallocation. It handles counts only. The [allocation experiment](01-allocation.md) separately examines how reservations are lost or reused after failure.
