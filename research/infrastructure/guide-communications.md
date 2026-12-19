# I3.3 · When to continue a communications trial

**Keep ordinary asynchronous text as a capacity candidate. Reject the
current emergency path and any claim of verified secret installation.**
These decisions select further experiments with dummy inputs. No path has
deployment approval.

Before testing, record the named people and devices, content secrecy
lifetime, acceptable metadata exposure, maximum gap between meetings,
custody budget, delivery deadline and tolerable recovery delay. Score each
recipient independently. A failed required check rules out that use case
under the tested conditions. Missing evidence leaves the decision open.

## Asynchronous messages

Use the [B2.1 schedules](../../workloads/messages.json) and
[cycle accounting](../../docs/capacity.md#text-profiles-across-a-refill-cycle).
Each row requires **zero** missed first valid displays. The inclusive
deadline runs from generation. Demand and caps apply to **each sending
direction of each pair**, without borrowing.

| Trial | Cycle | Text bytes used / cap | Fresh slots used / cap | Deadline |
| --- | --- | ---: | ---: | ---: |
| Personal, one missed meeting | 60 days | 124,800 / 128,000 | 720 / 768 | 3,600 s |
| Four fixed team members, six pairs | 14 days | 50,176 / 65,536 | 70 / 80 | 900 s |
| Dispatch to each of three stations | 364 idle days then one active day | 600 / 1,024 | 4 / 8 | 90 s |

All three fit the ordinary text count trial. The [disrupted personal
trace](../communications/relay.md) still misses two of four deadlines,
one absent and one at 3,601 seconds. Reject that delivery path under
the same faults. Full-cycle timing remains untested.

**Recount before changing profiles.** Preserving all personal content
in [message/1](../../specs/communications/message-profile.md) costs
19 extra bytes per 160- or 240-byte message even with only field 1.
The 720 copies require 138,480 bytes, **10,480 over budget**. At 2,308
bytes per active day the current pool covers 55 complete days. Revisit
the refill interval or allocation before testing expiry or replies.
Budget each fresh reply in the reverse direction. Each fresh slot takes
[4,165 authentication bytes](../authentication/bounds.md). Charge fresh
retries and abandoned reservations. Only an intact saved retransmission
can repeat the exact bytes without another reservation.

If hiding urgency, relationships or lengths is essential, reject the
baseline. The [transcript result](../proofs/transcript.md) assumes a
fixed send script, independent uniform single-use material and no
content-driven feedback outside that script. The relay distinguishes
one- and two-byte texts from 54- and 55-byte records. Even perfect
content secrecy under those assumptions leaves this disclosure intact.

## Urgent instructions

Emergency acceptance also requires **zero stale displays**. At one
station [the symbolic receiver](../endpoints/decisions.md#first-delivery-can-already-be-late)
displays the same previously unseen alert at either 90 or 91 seconds.
The latter fails both limits. Suppression alone leaves a miss. With
four verification attempts one invalid comparison blocks the genuine
follow-up. Five suffice for that [specific trace](../../tests/test_profile_receiver.py).
Attempts debit the receiver separately from sender slots. Count any
increase against the [lifetime verification cap](../authentication/bounds.md)
across all domains. No finite cap guarantees delivery through a blocking relay.

The [two-process witness](../communications/structured-interop.md)
computes reference tags over public fixtures and commits the verified
sequence and range before parsing. An altered tag consumes a debit
without parsing. A genuine unsupported required field leaves its
allocation spent without presentation. The full workload and relay
tests use symbolic verification. Public test material provides no secrecy.
None of these results demonstrates physical isolation or durable commit.

For expiry 90, the witness allows consideration at [90,90] with specific
local permission. It labels [91,91] expired and [90,91] uncertain.
Both can show historical content and both block time-dependent action.
These are [caller-supplied intervals](../../specs/communications/message-semantics.md)
on an agreed scale. The tag authenticates an assertion without proving
generation time, clock accuracy or timely display. Recheck at the action
instant. Block on missing expiry, unusable time, contradiction or lost
eligibility. [Interrupted execution](../communications/coordination.md)
can leave an unknown outcome. Never repeat it on silence alone.

Reopen only for a bounded fault model with independent clock evidence,
measured first displays after the idle period and recovery within the
declared deadline, including any independent fallback. Score drops too.
Neither acknowledgments nor clock improvements alone meet both limits.

## Secret provisioning, loss and migration

1. **Establish identity offline.** Follow the [pairing contract](../provisioning/ceremony.md).
   Recognize both operators and check device IDs and roles against independent
   inventory. Require fresh batch and context IDs, an immutable profile,
   independent directional data and authentication pools, source clearance,
   both load checks, both ready and activation records and cleared staging.
   Accept exactly two accounted endpoint copies. Quarantine both on any gap.
   The [manifest trial](../provisioning/manifest.md) checks metadata only.
   Matching reports cannot exclude a hidden copy.
2. **Distinguish delivery from installation.** For a dummy credential sent
   to an already verified pair, require independent confirmation of the
   intended device, version and installation before treating the change
   as complete. A [matched reply](../communications/requests.md) proves
   no such installation. Leave an unconfirmed result unresolved and
   reconcile before reissue. A message cannot bootstrap its own trusted
   binding, replenish the pad or authorize itself.
3. **Stop on loss or uncertain state.** Notify peers independently over
   an authenticated route. Retire both directions of every affected
   binding, treat retained material as exposed and revoke affected
   credentials. A missing device may keep its copy. Reverify replacements
   and issue new material and IDs. Never restore spent material. The
   [rollback control](../lifecycle/storage-faults.md) repeats a release,
   verifier debit number and display when its authority also rolls back.
   The protected model assumes independent surviving state. Actual durable
   writes, erasure, physical entropy and operator performance remain open.
4. **Reconsider the channel** if meetings slip beyond capacity, membership
   changes, loss recovery exceeds the allowed outage or copies cannot be
   controlled. If computational protection is acceptable, compare the
   [verified one-to-one Signal case](properties.md) over the same schedule.
   [PQXDH §4.1](https://signal.org/docs/specifications/pqxdh/) still
   requires identity checks and assumes classical authentication.
   [Triple Ratchet §§6–7](https://signal.org/docs/specifications/doubleratchet/)
   combines classical and post-quantum ratchets. Repeat identity verification
   after changes. Test delivery and recovery separately. If the required
   secrecy model excludes computational assumptions, leave that need unmet
   instead of silently switching. A profile change also needs a fresh
   context. Delayed traffic retains its original interpretation only
   while its old binding remains eligible.

## Reproduce offline

Run from the repository root. The sizing check changes only the inner
encoding and preserves the personal workload's byte lengths.

```sh
python3 - <<'PY'
from reference.communications.message import Field, encode_message
daily = sum(len(encode_message((Field(1, '!', 'x' * n),))) for n in [160]*10 + [240]*2)
print(daily, 60*daily, 128000//daily)
PY
python3 -m reference.communications.structured_interop
for name in workloads profile_receiver relay transcript structured_interop coordination requests manifest storage_faults
do
    python3 -m unittest discover -s tests -p "test_${name}.py" -v || exit 1
done
```
