# I2.5 · A gateway forwarding to changing web destinations

The gateway can have plenty of material left for origin A and still be unable
to forward the first request to origin B. The [fixture](../../workloads/onward_web.py)
gives B a verified identity but no prearranged pair secret and no access for an
offline visit. Both the pad and separate-PSK modes refuse that hop.

Run `python3 -m workloads.onward_web` and
`python3 -m unittest discover -s tests -p test_onward_web.py -v` offline.

## Protection and matched demand

A terminating proxy reads requests and responses and forwards identical
application bytes without caching. User-to-gateway protection ends at the
gateway. Gateway-to-origin protection starts there under a different binding.
The gateway sees content, timing and destination. Neither hop alone authenticates
the origin to the user. A browser-to-origin encrypted session through an opaque
relay would have different endpoints and is outside this trace.

| Visit | Gateway event | Origin | Request bytes | Response bytes | Fresh records per hop, forward / reverse |
| --- | --- | --- | ---: | ---: | ---: |
| 1 | Start | A | 1,000 | 8,176 | 1 / 2 |
| 2 | Clean unattended restart | A | 2,000 | 4,089 | 1 / 2 |
| 3 | First use of B | B | 3,000 | 8,177 | 1 / 3 |
| 4 | Return to A | A | 4,089 | 4,088 | 2 / 1 |

The two destination switches involve two independent onward pairs. A stays
enrolled while B is selected. No peer is replaced within a pair, so the
[I2.3 calculator](network-admin.md) reports zero `peer_changes` per hop.
The single gateway restart affects both existing pairs. B starts later.
All counts are requirements, including the refused request and hypothetical
response. No completed transfer follows from these counts.

## Independent totals

Apply the same 4,088-byte ceiling separately to each event and direction.
For example, B needs a third reverse record for one extra byte. Add eight
framing bytes and 4,165 authentication bytes per fresh record to the data
and authentication pools respectively. These are illustrative I2.3 sizes,
excluding wire costs and binary/1 expansion.

| Pair | Application bytes F/R | Records F/R | Data bytes F/R | Authentication bytes F/R | Trips at S = 4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| User to gateway | 10,089 / 24,530 | 5 / 8 | 10,129 / 24,594 | 20,825 / 33,320 | 2 |
| Gateway to A | 7,089 / 16,353 | 4 / 5 | 7,121 / 16,393 | 16,660 / 20,825 | 2 |
| Gateway to B | 3,000 / 8,177 | 1 / 3 | 3,008 / 8,201 | 4,165 / 12,495 | 1 unavailable |

The application requests 34,619 bytes across both directions. Counting both
legs doubles that to 69,238 byte-hops. Each pack supplies four slots per
direction or 2 × 4 × 8,261 = 66,088 unique bytes. Round each pair's larger
record count up to whole packs. Three initial trips and two refills would
supply 330,440 bytes, or 660,880 across both custody copies. With S = 5
the requirement falls to four trips and at S = 8 to three. A larger pack
for the gateway cannot establish the missing B binding.

## Alternatives and failure controls

- The pad needs fresh independent data and authentication material per record.
  A clean restart preserves allocation, replay and debit history at both
  existing pairs. The second visit fits exactly within the first pack's
  reverse slots on each. If the gateway instead loses trust in its pad
  history, halt both pairs for reissue. At S = 4 the user pair now needs
  1 + 2 packs and A needs 1 + 1. Including B this requires six trips, two
  of them specifically for reissue. An unattended rollback cannot resume
  pad service by itself.
- Under the [I1.2 assumptions](properties.md), WireGuard with a PSK requires
  three trips and 96 unique bytes across three distinct reusable secrets.
  Each secret supplements computational session establishment. It does not
  supply a fresh pad per request. WireGuard without a PSK and the hybrid SSH
  stream comparison require zero offline pair-secret trips given verified
  remote key distribution. Each assumes participating endpoints, trusted
  credentials and fresh session randomness after restart, including in the
  pad-history-loss control. These are separate computational channels, with
  no assumption of support by arbitrary web servers.
- The [controls](../../tests/test_onward_web.py) allow B provisioning to
  isolate the refusal, then remove identity verification to show every
  mode refuses B. Keeping a pad only on the user leg and using a separately
  authenticated computational channel onward would cost two pad trips at
  S = 4 under these assumptions. The onward leg would retain computational
  assumptions. No automatic downgrade, actual web traffic, credential
  management, downtime or live negotiation was exercised.
