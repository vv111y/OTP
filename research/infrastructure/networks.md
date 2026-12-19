# I2.2 · What determines a provisioning visit?

At 512 slots per direction, the two sites require six pad visits even
if the last restart preserves trusted state. The reason for the sixth
visit changes. Losing the ledger forces a reissue. Keeping it leaves a
shortage of forward slots. Counting visits alone hides the recovery risk.

Run the [matched comparison](../../workloads/networks.py) and
[hand checks](../../tests/test_networks.py) offline.

```sh
python3 -m workloads.networks
python3 -m unittest discover -s tests -p test_networks.py -v
```

## What the same workload means

Each alternative receives the same events, bytes and identities **within**
each scenario. The three applications have different demands. A byte-hop
counts one application byte crossing one protected leg. Forward runs from
the first endpoint to the second. The return path reverses the endpoints.

| Trace and boundary | Application bytes forward / reverse | Byte-hops | Peer changes | Clean / uncertain restarts affecting pairs |
| --- | ---: | ---: | ---: | ---: |
| [Administration](network-admin.md) from client to managed host | 480 / 16,872 | 17,352 | 1 | 1 / 1 |
| [Site tunnel](site-tunnel.md) from west gateway to east gateway | 7,000,000 / 8,000,000 | 15,000,000 | 2 | 1 / 1 |
| [Web](onward-web.md) from user to gateway and separately from gateway to A or B | 10,089 / 24,530 | 69,238 | 0 | 2 / 0 |

Administration ends at the host. Application authorization, logging and
onward connections remain separate. The site case excludes both local
networks. Loss of one gateway counts as one of the two identity changes.
Revoke the old identity, verify the replacement independently and retire
both directions of the old binding. A lost copy may survive.

The web gateway reads and forwards the entire 34,619-byte demand. A and B
account for 23,442 and 11,177 bytes respectively, adding another 34,619
byte-hops. Switching A → B → A retains A's binding. One gateway reboot
affects two existing pairs before B joins. The user trusts the gateway
for the onward exchange and gets no direct origin authentication from
these hops.

## One pack size across all traces

Use the [shared calculator](../../workloads/network_admin.py) at S = 512
slots per direction. A visit supplies one pair. Count each pair separately
even when the same gateway participates. No travel consolidation is assumed.
Supply counts unique secret bytes including unused capacity. Two custody
copies double physical inventory.

| Trace | Pad data / authentication bytes consumed if served | Pad visits (pairing + refill + reissue) | Pad supply in bytes | WireGuard with PSK visits / bytes | Ordinary WireGuard or hybrid SSH visits / pair-secret bytes, each |
| --- | ---: | ---: | ---: | ---: | ---: |
| Administration | 17,432 / 41,650 | 2 + 0 + 1 | 25,377,792 | 2 / 64 | 0 / 0 |
| Site tunnel | 15,029,392 / 15,302,210 | 3 + 2 + 1 | 50,755,584 | 3 / 96 | 0 / 0 |
| Web, including refused B demand | 69,446 / 108,290 | 3 + 0 + 0 | 25,377,792 | 3 / 96 | 0 / 0 |

**The default web trace cannot complete in pad or PSK mode.** B has no
prearranged secret and cannot receive a visit. Its hypothetical response
remains in demand. Larger packs on other hops cannot help. Allowing B a
visit removes that refusal. Withholding B's identity verification instead
blocks every mode there. A pad only to the gateway would require one visit
at S = 512 and leave onward protection to a separately selected channel.

The [I1.2 alternatives](properties.md) assume authenticated remote public-key
distribution. A separate PSK consumes 32 fresh bytes per initial or replacement
pair and is reused for session establishment. Zero pair-secret visits excludes
credential management, handshakes and device repair. Hybrid SSH compares
streams between participating processes. It provides no evidence of a routed
tunnel or support by arbitrary web servers. These counts establish neither
equal protection nor actual negotiation.

## Reproduce the thresholds

Round each event's bytes up to 4,088-byte payloads separately by direction.
Across all legs this gives 10, 3,674 and 26 records respectively. Add eight
protected bytes per record to byte-hops for data demand and charge 4,165
authentication bytes per record. The [B2.2 sizes](../../docs/media-workloads.md)
are illustrative. The comparison excludes binary/1 expansion, public wire
overhead, retransmissions and control traffic.

Within each pair, start a fresh period at initial provisioning, peer change,
loss or uncertain restart. Sum each direction's records within that period.
Take the larger total, divide by S and round up, with at least one pack.
Sum across periods and pairs. Each pack supplies 2 × S × 8,261 bytes.

| Trace | Larger directional totals per period | Visits at S = 4 | S = 8 | S = 512 | S = 734 | S = 735 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Administration | 4, 1, 1 | 3 | 3 | 3 | 3 | 3 |
| Site tunnel | 735, 734, 490, 245 | 553 | 277 | 6 | 5 | 4 |
| Web demand | 8, 5, 3 across three pairs | 5 | 3 | 3 | 3 | 3 |

Moving from 734 to 735 removes the last site refill. Supply falls from
60,635,740 to 48,574,680 bytes despite the larger pack. At S = 1,024,
the same four visits require 67,674,112 bytes. The smallest common S
eliminating refills is 735. Separate sizes of 4 for administration and 8
for web reach their respective visit floors with much smaller inventories.

## Restart controls

A clean restart retains trusted allocation, replay and debit state. If
those records become uncertain, stop pad use until independent reissue.
The administration and site traces therefore fail a requirement to resume
after that fault without intervention, even when the calculator allows
a later visit. Computational alternatives assume intact credentials,
any required PSK and independent fresh session randomness after reboot.

At S = 512, changing only the final restart to clean reduces administration
from three visits to two. At the sites the final two periods merge into
735 forward and 490 reverse records, still requiring two packs. Across
the trace there are now three refills and zero reissues. Conversely, with
B provisionable, changing the single web reboot to uncertain forces two
reissues and raises visits from three to five. PSK and public-key visit
counts stay fixed in all three controls. This simulation measures no
downtime, network performance, storage persistence or field cost.
