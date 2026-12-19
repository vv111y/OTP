# B3.4 · When does a refill pay for itself?

Under the [B3.3](logistics.md) two-pair schedule, encoding the file
raises the minimum usable entropy rate from **21,263,884 to 22,967,742
bit/s** at integer rates. For the site tunnel, six visits alone use
12,600 person-seconds. A 12,600-second service window fails at every
finite generation and copying rate.

All rates, service windows and prices below are hypothetical. Run the
[calculator](../../workloads/break_even.py) and [hand checks](../../tests/test_break_even.py)
offline.

```sh
python3 -m workloads.break_even
python3 -m unittest discover -s tests -p test_break_even.py -v
```

## Time and cost ask different questions

Take Q unique bytes supplied, N pair visits and two custody copies.
Generate at E usable bit/s after all conditioning and losses. Write
both copies at W B/s on one writer. Allow h seconds handling and t
seconds round-trip travel per visit. Keep all four stages serial.

| Quantity | Calculation |
| --- | --- |
| Unattended machine-seconds M | 8Q/E + 2Q/W |
| Person-seconds L | N(h + t) |
| Service seconds | M + L |
| Minimum E at fixed W | 8Q / (D − L − 2Q/W) |
| Minimum W at fixed E | 2Q / (D − L − 8Q/E) |
| Maximum trip seconds per visit, N positive | (D − M)/N − h |
| Pair provisioning cost U | mM + wL |

Delivery at the effective deadline D counts. For positive Q a nonpositive
rate-bound denominator means no finite rate suffices. A negative trip
limit rules out even local handoff. Zero throughput for a required stage
gives no finite duration or price. With no pair material or visits, this
component costs zero even with an idle workshop. Each rate bound holds
the other rate fixed. Use nonnegative integers or exact fractions.

Assume **m = 0.1 cost units per machine-second** and **w = 1 per
person-second**, including travel. For a matched alternative let X be
its other costs minus the pad's other costs over the same service period.
These unknowns include equipment, security operations, network charges,
credential management and downtime. The pad ties at **X = U_pad − U_alt**.
Above that threshold it costs less, below it costs more. If it needs
more labour, the highest wage at which it breaks even is
(X − m(M_pad − M_alt)) / (L_pad − L_alt). A negative
bound rules out every nonnegative wage in that case. With equal labour
the wage cancels.

The calculator reports required work even for a refused request.
`within_window` tests only the provisioning time. A true result can
coexist with a refused route or an exceeded loss limit.
`comparable_units` and `network_premiums` return no comparison for
missing throughput, a missed window or a recorded service barrier.
Any remaining comparison assumes the same application service is
acceptable on both sides. Unknown performance and security requirements
still need independent review.

## Encoded communications per pair-day

Use [B2.3](encoded-workloads.md) binary/1 packet sizes in both directions.
Count fresh repeats and abandons, exclude saved repeats, wire overhead
and the separate feedback sensitivity. Keep directional data and
authentication stocks separate. For P pairs with S days stocked and R
days remaining at order, [replenish](../../workloads/replenishment.py)
replaces S − R days per pair in P visits. Cap the requested window at
both R days of reserve and S − R days between orders.

For one pair, S = 2 and R = 1, assume stocks resized for two full days.
The original file authentication pool holds only one day. Exclude initial
pairing, reissue and changes of peer. Set E = 16,000,000, W = 100,000,000,
h = 300, t = 1,800 and D = 33,100 s.

| Workload | Data B | Auth B | Service s | Minimum integer bit/s | Required units |
| --- | ---: | ---: | ---: | ---: | ---: |
| File | 14,036,400,000 | 41,758,290,000 | 31,113.2388 | 14,936,285 | 5,001.32388 |
| Voice | 66,313,600 | 1,501,066,000 | 2,915.037392 | 404,895 | 2,181.5037392 |
| Video | 4,438,164,000 | 15,002,330,000 | 12,209.05688 | 5,080,625 | 3,110.905688 |

For example, file uses 10,026,000 × (1,400 + 4,165) = 55,794,690,000 B.
Restore B3.3's two pairs, S = 3, R = 1 and D = 86,400 s to isolate the
encoding change. Q becomes 223,178,760,000 B. Service takes 111,589.38 +
4,463.5752 + 4,200 = 120,252.9552 s against 112,078.15584 s before
encoding. Even instant copying would miss the reserve. At fixed W the
new minimum E is 8Q / 77,736.4248 bit/s.

A refill window is independent of the four-hour file delivery target,
150 ms voice and 300 ms video deadlines. File completion and retry
timing remain unproved. In the [matched replays](../communications/media.md),
reverse voice loses 3,600 packets against a cap of 1,800. Video passes
the loss cap but misses 18,000 deadlines each way with 301 ms repeats.
If every arrival must be timely, that service fails too. The calculator
checks the loss limit but does not replay arrival times. Apply the timing
requirement separately before comparing costs. Default retained ID limits
cannot handle the full schedules.

### Independent file checks

Choose E₀ = 14,878,584 bit/s and W₀ = 111,589,380 B/s to make the
one-pair divisions exact. Generation takes 30,000 s and two writes
take 1,000 s. Add 2,100 paid seconds. For a stable prepaired alternative
with zero recurring pair visits, assume X = 5,200 units per day. This
is a hypothetical allowance for the same file, retries and service
target. No alternative transport was benchmarked.

| Rate change | Machine s | Service s | Fits 33,100 s | Units | Pad cost minus alternative at D = 86,400 s |
| --- | ---: | ---: | --- | ---: | ---: |
| Double E₀ | 15,000 + 1,000 | 18,100 | Yes | 3,700 | −1,500 |
| Double W₀ | 30,000 + 500 | 32,600 | Yes | 5,150 | −50 |
| Neither | 30,000 + 1,000 | 33,100 | Yes | 5,200 | 0 |
| Halve W₀ | 30,000 + 2,000 | 34,100 | No | 5,300 | +100 |
| Halve E₀ | 60,000 + 1,000 | 63,100 | No | 8,200 | +3,000 |

The last column allows a full day so all five pass the timing test.
At the tie, one extra second handling or travelling adds one unit and
misses the shorter deadline. Cutting D to 33,099 s changes only timing.
Doubling w changes only cost, to 7,300 units. At D = 3,100 s, copies
and labour alone use the entire window even before generation.

## Finite network traces

Use [I2.2](../infrastructure/networks.md) at 512 slots per direction.
Keep its illustrative framing, event rounding, identity changes and
restart rules. Charge the actual supply required, including unused
capacity. Sum B3.3 stage times over all required visits once. These
events have no daily recurrence. The 14,400 s window limits total
workshop time across a trace. It cannot bound individual outages or
prove visits can occur when needed. Use E = 16,000,000 bit/s and
W = 100,000,000 B/s, with 300 s handling and 1,800 s travel per visit.

| Trace | Pad data + auth B consumed if served | Pairing + refill + reissue | Pad supply B | Pad service s | Minimum integer bit/s | PSK visits / B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Admin | 17,432 + 41,650 | 2 + 0 + 1 | 25,377,792 | 6,313.19645184 | 25,067 | 2 / 64 |
| Site | 15,029,392 + 15,302,210 | 3 + 2 + 1 | 50,755,584 | 12,626.39290368 | 225,708 | 3 / 96 |
| Web demand | 69,446 + 108,290 | 3 + 0 + 0 | 25,377,792 | 6,313.19645184 | 25,067 | 3 / 96 |

Each pad visit supplies 2 × 512 × 8,261 B. WireGuard with a separate
PSK takes 32 B per initial or replacement pairing. Ordinary WireGuard
and hybrid SSH each have zero pair-secret visits and bytes under the
remote identity assumptions. Apply the same workshop prices to all.

| Trace | Pad units | PSK units | X to tie PSK | X to tie either zero-visit path |
| --- | ---: | ---: | ---: | ---: |
| Admin | 6,301.319645184 | 4,200.000003328 | 2,101.319641856 | 6,301.319645184 |
| Site | 12,602.639290368 | 6,300.000004992 | 6,302.639285376 | 12,602.639290368 |
| Web **only if B permits a visit** | 6,301.319645184 | 6,300.000004992 | 1.319640192 | 6,301.319645184 |

For site, 50,755,584 / 2,000,000 + 101,511,168 / 100,000,000 =
26.39290368 machine-seconds. The PSK needs 0.00004992 machine-seconds.
Three extra visits add 6,300 person-seconds. At X = 6,302 the pad costs
more. At 6,303 it costs less. Increasing the round trip to 2,100 s
would use the entire site window on labour alone.

- Admin ends at the managed host and the tunnel at the site gateways.
  Both pad traces require attended reissue after uncertain state. Demand
  unattended restart with `Workshop().network_premiums('site', unattended=True)`
  and all pad comparisons disappear.
- Web crosses a terminating gateway and two onward bindings. Default
  origin B cannot receive a visit. Both pad and PSK refuse, independent
  of rates or budget. Reproduce the conditional row with
  `Workshop().network_premiums('web', b_offline=True)`. Withhold identity
  verification and every mode refuses.
- Zero visits assume working credentials, identity verification and
  post-restart session randomness. SSH stream accounting does not
  establish a routed tunnel or web support. Protection, trust at each
  endpoint and service availability differ across alternatives.

These thresholds provide no field feasibility or procurement evidence.
[B3.1 and B3.2](../../docs/projects/capacity.md#b3--estimate-field-costs)
still need measured usable entropy, copy and custody timing, labour
and costs, matched alternatives and evidence of sustained delivery
within the application limits.
