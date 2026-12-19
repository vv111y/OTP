# C3.2 · Matched voice and video replay

Both video directions meet the 1% loss limit, yet all 6,000 repeat arrivals miss the deadline in the 301 ms stress case. Moving those arrivals one millisecond earlier saves 6,000 deadlines at exactly the same material cost. Reverse voice fails the loss limit even with ample reserves.

```sh
python3 -m experiments.communications.media
python3 -m unittest discover -s tests -p test_media.py -v
python3 -c "from experiments.communications.media import compare; print([r.deadline_misses for r in compare(retry_ms=300)['video'].values()])"
```

## One synthetic hour

[Replay](../../experiments/communications/media.py) uses [B2.2](../../workloads/media.json) rates, counts and independent pools with the same [C3.5 schedule and accounting](media-voice.md) for both profiles. Generate a packet every 20 ms for voice and 2 ms for video. Use the existing loss positions and 40/90/150/151 ms delays for first arrivals. Distribute repeats across initial losses whenever the cumulative integer share increases, then fresh repeats across those repeats by the same rule. Forward video retries losses 5 and 9 in each block of nine, with every fourth repeat fresh. Reverse retries every ninth loss from the saved frame. Voice has no repeats.

| Stream | Initial losses | Saved / fresh repeats | Unrecovered | Late | Misses | Attempts | Overtakers | Peak jitter |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Voice A→B | 1,800 | 0 / 0 | 1,800 | 180 | 1,980 | 178,200 | 1,260 | 111 ms |
| Voice B→A | 3,600 | 0 / 0 | 3,600 | 180 | 3,780 | 176,400 | 1,260 | 111 ms |
| Video A→B | 18,000 | 3,000 / 1,000 | 14,000 | 4,000 | 18,000 | 1,786,000 | 584,128 | 261 ms |
| Video B→A | 18,000 | 2,000 / 0 | 16,000 | 2,000 | 18,000 | 1,784,000 | 343,328 | 261 ms |

A repeat arrives 301 ms after original generation by assumption. Deadlines include 150 ms for voice and 300 ms for video. Every arrival costs an attempt, even when late. Only unrecovered or budget-dropped packets count toward the loss cap of 1,800 for voice or 18,000 for video. Misses also include late arrivals. Jitter is the largest absolute change in delay between consecutive arrivals in **source order**, skipping missing packets. An overtaker beats at least one earlier packet to the receiver.

## Independent pools

A packet carries rate × interval in ms / 8,000 bytes plus padding. Replace the illustrative framing with one [binary/1 object](files.md) per packet. Each costs 64 header bytes plus four bytes per started three-byte group. The [tests](../../tests/test_media.py) compare these sizes with actual synthetic one-record exchanges in both video directions and voice.

| Stream | Object B | Protected B | Slots | Data B | Authentication B | Wire B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Voice, each way | 80 + 8 | 184 | 180,200 | 33,156,800 | 750,533,000 | 42,660,000 |
| Video A→B | 1,250 | 1,732 | 1,801,500 | 3,120,198,000 | 7,503,247,500 | 3,220,140,000 |
| Video B→A | 500 | 732 | 1,800,500 | 1,317,966,000 | 7,499,082,500 | 1,414,570,000 |

For example, forward video needs 1,800,000 original slots, 1,000 fresh repeat slots and 500 abandoned slots, each costing 4,165 authentication bytes. The 3,000 saved repeats add only wire traffic. All 1,804,000 transmissions cost 1,732 + 53 wire bytes each.

No direction depletes its 400 GB data or 50 GB authentication pool. Repeating the hour once daily without refill gives 66 whole voice days or six video days before authentication limits service. A three-packet control with one prior abandonment and either pool one byte short of four slots refuses the third packet at 40 ms for voice or 4 ms for video. Already consumed bytes stay spent.

This is a constant-state timing and cost simulation. It assumes sufficient receiver IDs and attempts. The trace charges retries before the next reservation and supplies the effective arrival directly. It does not demonstrate that a sender can detect loss in time or retain the required copy. No feedback traffic, codec, buffering, live network, sustained tag processing, durability or quality of service was tested.
