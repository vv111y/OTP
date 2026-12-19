# C3.6 · Pairwise fan-out

A four-person team needs six pairings. Adding a fifth participant increases the message count by 25% and the number of protected copies by two thirds. A new pairing does nothing to refill a depleted direction between existing members.

```sh
python3 -m experiments.communications.pairwise_groups
python3 -m unittest discover -s tests -p test_pairwise_groups.py -v
```

## One fixed roster per cycle

[The model](../../experiments/communications/pairwise_groups.py) replays the [B2.1 small_rd_team profile](../../workloads/messages.json) in generation order, breaking ties by sender order. Each participant authors two 1,024-byte messages and three 512-byte messages per day. Fourteen days give 70 messages and 50,176 UTF-8 bytes per author. The earlier member of each pair is A. Each ordered route spends from its own initial 65,536 data bytes and 80 authentication slots, leaving 15,360 bytes and 10 slots. Neither purpose nor direction can lend to another.

For N senders who also receive, multiply each author's demand by N − 1 to count copies. Each fresh copy adds 53 wire bytes and spends a separate 4,165-byte authentication slot under [C2.3](interop.md). The public 16-byte tag is already in the 53 bytes.

| Members | Pairs | Authored messages | Frames | Data B | Authentication B | Wire B | Unique provisioned B |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 1 | 140 | 140 | 100,352 | 583,100 | 107,772 | 797,472 |
| 4 | 6 | 280 | 840 | 602,112 | 3,498,600 | 646,632 | 4,784,832 |
| 5 | 10 | 350 | 1,400 | 1,003,520 | 5,831,000 | 1,077,720 | 7,974,720 |

Call `small_rd_team()` for the four original participants or pass an ordered list of distinct labels to give each listed person the same author schedule. Provision each pair with 2 × (65,536 + 80 × 4,165) bytes under the [fixed layout](../provisioning/manifest.md). Two protected copies per pair double the four-member inventory to 9,569,664 bytes before metadata. Refills, cover, padding, retries and membership signaling are outside this cycle.

## Roster changes and failures

[Tests](../../tests/test_pairwise_groups.py) use the smaller [offline pairing fixture](../provisioning/ceremony.md) of 12 bytes and two slots per direction. One complete pair costs 16,684 unique bytes, also checked against the two-process witness. A context number stands for a fresh batch and context within this run. Each membership change assumes all surviving parties agree offline, retirement takes effect before new use, and every new pairing completes the full identity, loading and activation checks. An unchanged label on a replacement device still needs a fresh ceremony.

| Event | Cumulative pairs issued | Pairs retired | Active pairs |
| --- | ---: | ---: | ---: |
| Start A, B, C. A sends three bytes to B and C. | 3 | 0 | 3 |
| Join D. | 6 | 0 | 6 |
| C departs. B sends three bytes to A and D. | 6 | 3 | 3 |
| C rejoins with all fresh pairings. | 9 | 3 | 6 |
| E replaces D. | 12 | 6 | 6 |
| B replaces its device under the same label. | 15 | 9 | 6 |

Through E's arrival, A→B and B→A each retain three bytes and one slot spent. The four copies including retired directions cost 12 data bytes, 16,660 authentication bytes and 224 wire bytes. Total issuance through that step is 12 × 16,684 = 200,208 bytes. Replacing B then retires every B route in both directions. Only fresh contexts start at zero. Retired consumption stays in the totals and no unused suffix is reclaimed.

- `Group.send` admits each copy independently. If A→B is out of either pool and C has just joined, A can still send to C. Refusal advances neither cursor on A→B and does not block B→A. Subtract frames from demands to count refusals.
- An unavailable recipient is modeled as a loss **after emission**. The sender cannot use that observation to avoid paying for the copy. One unavailable peer and one reachable peer still cost two slots and 108 wire bytes for a one-byte message. No refund occurs when the unavailable peer returns. This case cannot satisfy the trial's zero-miss limit.

A sent copy does not establish a valid display within 900 seconds. This sender-side accounting does not execute the full tag path, score receiver attempts or deadlines, authenticate a roster change, guarantee simultaneous delivery, revoke hidden copies or establish durable state. It uses independent pairs only.
