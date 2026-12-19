# F3.2 · What record sizes and timing add to a prior

A relay that already favors conversation A over B can identify the right script in 8 of 12 weighted cases without seeing any traffic. Equalizing record lengths still lets it identify 9 of 12 from timing. Ordinary v1 sizes distinguish all 12 in this deliberately small example.

## Two synthetic conversations

Both scripts use three fresh direction-0 records on the same public path. The labels A and B below identify the two alternative scripts. Ingress is at 0, then 10 or 40, then 60 seconds. The relay forwards immediately. There are no retries, gaps in allocation, reverse frames or responses. The [C2.2 relay](../communications/relay.md) supplies the trace. Compare only the ordered ingress times, complete public headers and record byte counts. Release observations repeat that information under this schedule.

| Script | Original UTF-8 byte counts | v1 records on wire | Public data offsets | Weight at 10 s | Weight at 40 s |
| --- | --- | --- | --- | ---: | ---: |
| A | 8, 24, 16 | 61, 77, 69 | 0, 8, 32 | 6 | 2 |
| B | 24, 8, 16 | 77, 61, 69 | 0, 24, 32 | 1 | 3 |

Each script totals 207 wire bytes. Even if the first record is missed, the second offset differs. Equal total traffic alone therefore does not hide the sequence of lengths.

For the length-hiding comparison only, put a two-digit ASCII byte count, the original synthetic text and enough spaces to fill 32 bytes **inside** each protected payload. Both scripts now show lengths 32, offsets 0, 32, 64 and wire sizes 85, 85, 85. Sequence numbers remain 0, 1, 2. This adds 48 data bytes and 48 wire bytes per conversation, with three authentication slots either way. It models a fixed bucket for these sizes. It does not add a padding mode to [v1](../../specs/communications/envelope.md).

## Prior and observation

Treat the weights as a stipulated distribution over 12 equally weighted cases. The observer knows this table and the packing policy, but initially knows neither script nor timing. Its prior probability of A is 8/12. For each distinct observation group, choose the more probable label. Summing the larger count in each group gives the number of correct choices.

| Observation available | Probability of A given observation | Correct choices | Gain over prior |
| --- | --- | ---: | ---: |
| Background only | 2/3 | 8/12 | 0 |
| Ordinary ordered record metadata | 1 or 0 | 12/12 | 4/12 |
| Fixed lengths, original timing | 6/7 at 10 s, 2/5 at 40 s | (6 + 3)/12 | 1/12 |
| Fixed lengths, middle ingress always at 10 s | 2/3 | 8/12 | 0 |

The last row is a matched timing control. It removes the timing difference by construction. The gain measures the change in correct classification probability. Holding the original timing distribution fixed, exposing lengths as well adds 3/12 beyond timing alone. Different priors or overlapping lengths can change these numbers.

[Reproduce the checks](../../tests/test_metadata.py) with `python3 -m unittest discover -s tests -p test_metadata.py -v`. Each trial resets the public symbolic fixture. Only metadata enters the grouping. No ciphertext or tag contents, receiver verdicts or private state are compared. [F3.1](transcript.md) conditions on an already known send script. Here the observer learns some of that script. Even with equal lengths the context links records, and direction, count, timing and duplication patterns remain observable where present. No identity, actual urgency, delivery or operational confidentiality follows from these synthetic labels.
