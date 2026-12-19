# C4.4 · A timely alert can still be too late to act

The first emergency alert arrived exactly at its 90-second limit. Both
profiles showed it on time. The negotiated receiver sent a device receipt,
then declined the action one second later. The receipt itself arrived late.

Reproduce the [five paired cases](../../tests/test_coordination_results.py)
from the repository root.

```sh
python3 -m unittest discover -s tests -p 'test_coordination*.py' -v
```

## What counts as success

Use the [B2.1 emergency schedule](../../workloads/messages.json) for one
station after 364 idle days. Dispatch sends three distinct 120-byte alerts
at 0, 15 and 30 seconds, then 240 bytes at 3,600 seconds. For **each**
message, score the first valid local presentation within 90 seconds of
generation, inclusive. Count a later presentation as both stale and missed,
even if clearly labeled. Absence through the horizon at 3,691 seconds is a
miss. The original trial permits zero misses and zero stale displays.

Keep three separate observations for the [opt-in workflow](coordination.md).

- The display reports declared validity using the receiver's clock interval.
- With explicit local consent, attempt the simulated effect one second after
  first presentation. Require known validity at that instant. Count only
  observed committed effects. No delayed retry.
- Separately permit a device receipt at presentation, if eligible. Require
  a matched reply at dispatch by the same absolute deadline to score it
  on time. Allow one second for the return. No response to a response.

Replay the [C2.2 symbolic baseline](relay.md) and check the same outcomes
with [reference tags](structured-interop.md) under ordinary `text/1`.
Then use a separate preprovisioned `message/1` context after proposal,
agreement and confirmation with both parties' consent. Only the latter
requests receipts and evaluates actions. The ordinary profile has neither
decision, so its action and receipt counts are inapplicable.

## Matched observations

Only the first alert changes forward schedule. All other messages arrive
at generation. Boundary, late and uncertain runs include a duplicate one
second after first delivery. It costs no further attempt. The loss run
drops alert 0 on the outward leg and the receipt for alert 1 on return.

| Case | Alert 0 age | Timely / stale / absent, either profile | Expired / unknown labels | Effects | Receipts sent | On time / late / unknown at dispatch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct | 0 s | 4 / 0 / 0 | 0 / 0 | 4 | 4 | 4 / 0 / 0 |
| Boundary | 90 s | 4 / 0 / 0 | 0 / 0 | 3 | 4 | 3 / 1 / 0 |
| Late | 91 s | 3 / 1 / 0 | 1 / 0 | 3 | 3 | 3 / 0 / 1 |
| Uncertain | 90 s | 4 / 0 / 0 | 0 / 1 | 3 | 3 | 3 / 0 / 1 |
| Loss | Absent | 3 / 0 / 1 | 0 / 0 | 3 | 3 | 2 / 0 / 2 |

Use aligned synthetic seconds starting at day 364 on the profile's
[time scale](../../specs/communications/message-profile.md). Expiry and
reply deadline equal generation plus 90. The harness supplies exact clock
intervals except for the uncertain first receipt at the station, with
relative interval [89,91] at presentation and [90,92] at action. Both
span expiry. The independent scorer knows the simulated delivery time.
The endpoint gets only its asserted interval. There is no clock evidence.

The late run still fails both emergency criteria. Labeling blocks the
effect without fixing the late display. In the loss run, dispatch observes
two overdue requests with receipt unknown. The station executed one of
them and never saw the other. A [device receipt](requests.md) attests to
acceptance under this model. Recipient acknowledgment and substantive
answers require separate decisions. No reply proves comprehension or
execution. Interrupted effects can remain uncertain.

## Costs and visibility

Each reference-tag context has 1,024 data bytes, eight slots and four
verification attempts per direction. The symbolic C2.2 control provisions
only the forward direction at those limits. Requests and replies consume
one fresh slot each. [Field encoding](../../specs/communications/message-profile.md)
adds 19 bytes for content framing, 15 each for the eight-digit expiry and
reply deadline and 13 for the device request. A return costs 96 data bytes
for its typed content and original reference. Each frame adds 53 wire bytes
and consumes 4,165 authentication bytes.

| Leg | Data bytes | Authentication bytes | Wire bytes into relay | Out of relay, direct / duplicate / loss |
| --- | ---: | ---: | ---: | ---: |
| Ordinary forward | 600 | 16,660 | 812 | 812 / 985 / 639 |
| Negotiated forward | 848 | 16,660 | 1,060 | 1,060 / 1,295 / 825 |
| Return per receipt | 96 | 4,165 | 149 | One copy per delivered receipt |

Direct and boundary returns cost 384 data and 16,660 authentication bytes,
with 596 wire bytes each way through the relay. Other runs spend 288 data
and 12,495 authentication bytes for 447 ingress bytes. Loss delivers only
298 of those bytes. Forward verification debits are four except for three
under loss. Reverse debits equal delivered receipts, including late ones.

The relay can link public context, direction, sequence, offset, length,
timing and identical repeats. For these known scripts, 173-byte alerts
become 235 bytes and immediate 149-byte reverse frames suggest receipt
requests. The reference and expiry remain inside the protected payload.
Traffic alone cannot certify the workflow outcome. Public test material
offers no secrecy. Response timing also goes beyond the fixed-script
[transcript assumptions](../proofs/transcript.md).

The two profiles replay independent workloads with the same relative
times. The harness batches sends, then forward and reverse playback. No
later offer depends on an earlier result. The four-entry request tables,
logical history, action outcomes, prior bindings, serials and core ledgers
must survive wherever the workflow relies on them. Negotiation uses
[trusted control events](negotiation.md) without an encoded transport.
Actual control traffic, durable state size, recovery, physical clock bounds,
rendering, operator behavior and performance under a live workload still
need independent evidence. Nothing here executes an external action.
