# C3.3 · Who can speak for a small team?

**Keep independent pairs when a recipient needs to distinguish one colleague
from another.** A shared broadcast saves two thirds of sender traffic on
the fixed four-person trial. It also gives every member the same verification
material. On the membership-change trial it requires more bytes to be
loaded across devices.

## What is being compared

Use the [C3.6 baseline](pairwise-groups.md). Each pair has two independent
directions. Compare a hypothetical broadcast group with one independent
stream per author for the life of one roster. Each stream has its own data
and authentication pools. Every current device holds a copy of every stream.
Only its designated author is authorized to allocate from a stream. The
author pays for one fresh record, then the relay forwards identical copies.
Each recipient needs its own verification budget and spent history.

Assume a trusted offline roster decision, exclusive release, independent
new material and synchronized activation. Bind each stream to its designated
author, devices and roster generation. For pricing only, allow 53 public
bytes per record and 4,165 secret bytes per fresh authentication slot
as in [C2.3](interop.md). Assume local bindings identify the stream without
extra wire fields. The current two-party envelope, [pairing ceremony](../provisioning/ceremony.md)
and tag analysis do not establish a group protocol or a multi-receiver
acceptance bound. This comparison implements no group cryptography.

## Four people for fourteen days

Replay [small_rd_team](../../workloads/messages.json) with no retries or
loss. Each person authors 70 messages and 50,176 UTF-8 bytes. Each stream
starts with 65,536 data bytes and 80 slots, or 398,736 bytes. For four
authors, count twelve ordered pair directions or four shared streams.

| Quantity | Independent pairs | Shared broadcast |
| --- | ---: | ---: |
| Authored messages / recipient copies required | 280 / 840 | 280 / 840 |
| Fresh records | 840 | 280 |
| Data bytes consumed | 602,112 | 200,704 |
| Authentication bytes consumed | 3,498,600 | 1,166,200 |
| Sender to relay, bytes | 646,632 | 215,544 |
| Relay to recipients, total bytes | 646,632 | 646,632 |
| Unique material issued, bytes | 4,784,832 | 1,594,944 |
| Bytes loaded across all devices | 9,569,664 | 6,379,776 |

Both cases require 840 recipient checks for a clean delivery. Three copies
of each shared upload explain the unchanged relay egress. If a recipient
is unavailable after emission, the sender still spends the material and
the recipient may miss the 900-second deadline. No timing result follows from these counts.

## Same roster changes, smaller fixture

Use the [C3.6 change sequence](../../tests/test_pairwise_groups.py). A
stream now costs 12 + 2 × 4,165 = 8,342 bytes. A new pair takes two
streams copied to two devices. Independent pairs retire both directions
touching a departing or replaced device and preserve every unaffected
cursor. The shared proposal retires **all** streams on every change.
For each new roster of size N, issue N fresh streams and load N² stream
copies. Never reclaim old suffixes. Each row gives new issuance for that
step, including capacity that may go unused.

| Event | New pairs | New shared streams | Pair bytes loaded | Group bytes loaded |
| --- | ---: | ---: | ---: | ---: |
| Start A, B, C. A sends three bytes. | 3 | 3 | 100,104 | 75,078 |
| D joins. | 3 | 4 | 100,104 | 133,472 |
| C leaves. B sends three bytes. | 0 | 3 | 0 | 75,078 |
| C rejoins. | 3 | 4 | 100,104 | 133,472 |
| E replaces D. | 3 | 4 | 100,104 | 133,472 |
| B replaces its device under the same name. | 3 | 4 | 100,104 | 133,472 |
| **Total** | **15** | **22** | **500,520** | **684,044** |

The pair trial issues 250,260 unique bytes versus 183,524 shared bytes.
The group loads more copies despite needing less unique material. The
two three-byte messages cost four pair records or two broadcasts, 224
or 112 upload bytes respectively. Both require 224 onward bytes. Costs
exclude operator time, coordination traffic and physical destruction.

## Two reasons to stop

**Stale membership.** D must receive no earlier stream when joining.
Suppose C leaves but B still believes the four-person roster is current.
Under that stale view B may still address C directly in the pair model.
In the shared case, deleting C from the relay list alone leaves C holding
the old streams, including B's. Do not release B's post-departure message
until the remaining devices agree on the change, close old eligibility and
confirm all required fresh loads. Quarantine incomplete replacements.
Reject delayed old-generation group traffic after cutover, even at the cost
of a miss. An unreachable device may retain old material. A later rejoin
must not give C the intervening generation.

**Failed attribution.** Before C leaves, A receives a record labelled B.
If B and C both possess the symmetric material for that stream and either
can use it, the shared credential gives A no basis to resolve a dispute
over who authored the record. An allocation policy alone cannot settle it.
With independent pairs, C's ordinary holdings exclude B→A material. This
narrows the trust boundary for an honest A, but A also holds a copy and
cannot prove B's authorship to a third party. Neither design establishes
human intent. Reconsider the group comparison only with independent
evidence for the required sender distinction and roster cutover, or a
workload that explicitly accepts collective authorship.

Run the [accounting checks](../../tests/test_group_costs.py) offline.

```sh
python3 -m unittest discover -s tests -p test_group_costs.py -v
python3 -m unittest discover -s tests -p test_pairwise_groups.py -v
```
