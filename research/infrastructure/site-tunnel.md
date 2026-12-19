# I2.4 · Two sites with changing gateways

A larger pack cuts required visits from six to four in this synthetic trace, while increasing unique pad supply by one third. Both sizes still require a visit after loss of trusted consumption state.

## Match the protection boundary

A west application sends data to its local gateway. The protected hop runs from the **west gateway to the east gateway**, with a reverse flow between the same endpoints. The east gateway forwards traffic locally. Neither LAN leg is protected by the modeled hop. Neither endpoint label identifies an individual user. A compromised gateway can observe the data.

Compare hypothetical paired pad gateways and WireGuard peers with and without a separately provisioned PSK. Include hybrid SSH as a byte-stream comparison between gateway processes for this application only. That row does not establish routed tunnel functionality. All modes assume independent verification of replacement identities. See [I1.2](properties.md) for differing authentication and key-establishment assumptions.

## Replay the fixture

```sh
python3 -m workloads.site_tunnel
python3 -m unittest discover -s tests -p test_site_tunnel.py -v
```

The [fixture](../../workloads/site_tunnel.py) returns the unchanged [I2.3 Hop](network-admin.md). Pass `site_tunnel(forward_unit=F, reverse_unit=R)` to `workloads.network_admin.compare` with `slots_per_direction=S`. F and R are independent integer byte units, both 1,000,000 by default. Events precede their demand. These are raw application bytes with no packet captures, retransmissions or measured timing.

| Event | Forward | Reverse | Default fresh records F/R |
| --- | ---: | ---: | ---: |
| Start the pair | 2F | R | 490 / 245 |
| East restarts with trusted state | F | 2R | 245 / 490 |
| East is lost and replaced | F | 3R | 245 / 734 |
| West changes peer identity | 2F | R | 490 / 245 |
| West restarts with uncertain pad history | F | R | 245 / 245 |

A loss counts once as a peer change. Retire both directional pools, replace credentials, verify the new peer and reissue pair secrets. Do not infer that any lost copy was destroyed. The final restart assumes computational credentials remain trustworthy and new sessions can use fresh randomness. Pad use must stop until fresh material and state are available.

## Independent arithmetic

Every alternative sees 7F forward and 8R reverse, two peer changes and two restarts. Apply the illustrative 4,088-byte packing **per event and direction**. One, two and three million bytes leave remainders 2,528, 968 and 3,496 after 244, 489 and 733 full payloads. The partial records raise totals to 1,715 forward and 1,959 reverse. Adding eight encrypted bytes per record gives 7,013,720 and 8,015,672 data bytes. At 4,165 authentication bytes each, authentication demand is 7,142,975 and 8,159,235. These sizes follow I2.3, excluding v1 base64 expansion.

The four pad periods require (735, 735), (245, 734), (490, 245) and (245, 245) records. Each visit provisions S slots **in each direction**. Use the larger directional count per period and round up to whole packs, with a minimum of one. At S = 512 this gives 2 + 2 + 1 + 1 visits. Start, loss and change need three pairings, rollback one reissue, and the first two periods one refill apiece. At S = 734 only the first period needs a refill. At S = 735 none does.

| Alternative | Pair-secret visits | Unique pair material supplied |
| --- | ---: | ---: |
| Pad, S = 512 | 6 | 50,755,584 bytes |
| Pad, S = 1,024 | 4 | 67,674,112 bytes |
| WireGuard with PSK | 3 | 96 bytes |
| WireGuard without PSK | 0 | 0 separately provisioned bytes |
| Hybrid SSH stream | 0 | 0 separately provisioned bytes |

Pad supply includes unused capacity, visits × 2 × S × 8,261 bytes. Each peer holds its own copy. The PSK case uses 32 bytes at start, loss and change. Public-key distribution is assumed authenticated remotely, excluding its cost, device replacement travel and handshake traffic. No row establishes equivalent security.

The [controls](../../tests/test_site_tunnel.py) replace the final rollback with a trusted restart. At S = 1,024 the last two periods then fit together and visits fall to three. If physical visits are unavailable the pad and PSK rows retain their demand but refuse service. Without verified identities all rows refuse. No real tunnel, traffic or unattended recovery was tested.
