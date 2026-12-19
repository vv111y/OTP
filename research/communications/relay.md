# C2.2 — Opaque relay and observable delivery

Reproduce from the repository root:

    python3 -m experiments.communications.relay
    python3 -m experiments.communications.relay --hex
    python3 -m unittest discover -s tests -p test_relay.py -v

The module composes the C2.1 actual XOR sender/receiver and v1 codec with a
deterministic offline byte relay. `Relay.ingest` receives immutable bytes
and an ingress time; its delivery schedule can contain zero times (drop),
one (normal or delayed), or many (duplicate). Releases are ordered by time,
then by ingress order. Delaying an earlier record beyond a later release
reorders delivery. The relay accepts arbitrary opaque bytes and holds
only ingress and release events. It neither parses a frame to transport it
nor calls the endpoint, receives decisions, or accesses the trusted oracle.
Playback and scoring are separate in the harness. Equality of forwarded
records to ingress records is checked byte for byte, not inferred from
a checksum. The report includes public header fields, timestamps, byte
counts and abbreviated SHA-256 fingerprints for convenient comparison;
`--hex` exposes complete synthetic records.

## Matched trials

Read the timings, size, numbering, deadline and pool limits from
[B2.1](../../workloads/messages.json). Choose the first four personal
routine messages from contact A to B on the first active day (numbered
0, 2, 4, 6 in the two-sender profile) and all four dispatch messages to one
station on the first active day after the emergency idle interval
(numbered 0–3). Use the full per-direction budget from the respective
profile for this single link, four inbound verification attempts, and no
reverse traffic. This is a slice, not a complete refill cycle, team or
multistation trial; the 364 quiet days are represented by starting the
four emergency messages at day 364, with reported times relative to that
day, without simulating physical aging. The four attempts reproduce
[H1.2](../endpoints/decisions.md#first-delivery-can-already-be-late).
The endpoint's committed local decision is scored as an immediate first
display if it carries text. There is no actual rendering or response.

Each trial begins with newly constructed dummy endpoints and a
deterministic **public** fixture for the XOR bytes (SHAKE-256 expansion
of a fixed public label and test context; *not* a physical entropy source
or cryptographically secret generator). The two matched runs of each
profile reuse that public fixture, including the context and pad bytes,
only as counterfactual comparisons in separately reset simulations.
They do not represent concurrent or repeated use of an actual pad or
provisioned context. The initial emitted records must be identical;
only release schedules differ. C2.1's trusted first-release symbolic
oracle and all-zero tags remain unchanged. No real authentication or
cryptographic confidentiality is demonstrated.

| Personal seq / frame bytes | Ingress (s) | Direct release (s) | Disrupted release (s) |
| --- | ---: | ---: | --- |
| 0 / 213 | 28800 | 28800 | 32401 |
| 1 / 213 | 32400 | 32400 | 32400, 32402 |
| 2 / 213 | 36000 | 36000 | dropped |
| 3 / 213 | 39600 | 39600 | 39600 |

The personal deadline is 3,600 seconds inclusive. In the disrupted run,
seq 1 arrives before seq 0. Both authenticate symbolically and display.
The copy of seq 1 is rejected as replay, without a further attempt.
Seq 2 never reaches the receiver and consumes no verification attempt
but the sender's data and authentication allocations remain spent.
The ingress and egress byte totals are identical, 852 each, **despite**
one loss and one duplicate: aggregate volume alone does not measure
delivery. The ordered record trace distinguishes them.

| Emergency seq / frame bytes | Ingress (s) | Boundary release (s) | Late release (s) |
| --- | ---: | --- | --- |
| 0 / 173 | 0 | 90, 91 | 91, 92 |
| 1 / 173 | 15 | 15 | 15 |
| 2 / 173 | 30 | 30 | 30 |
| 3 / 293 | 3600 | 3600 | 3600 |

The deadline is 90 seconds inclusive. Both runs show all four messages
once, including seq 0 delivered behind seq 1 and 2. Receiver decisions
(including verification debits and local text) and forwarded record bytes
are identical between the two runs. Changing only the first record's
release times from 90/91 s to 91/92 s changes the score. The duplicate is
a replay refusal in both; it costs no verification attempt. The last
attempt still allows the follow-up to display.

| Trial | In/out bytes | First display ages (s), by original sequence | Deadline misses | Stale displays | Sender data bytes / slots | Receiver attempts left |
| --- | --- | --- | ---: | ---: | --- | ---: |
| Personal direct | 852 / 852 | 0, 0, 0, 0 | 0 | 0 | 640 / 4 | 0 |
| Personal disrupted | 852 / 852 | 3601, 0, absent, 0 | 2 | 1 | 640 / 4 | 1 |
| Emergency boundary | 812 / 985 | 90, 0, 0, 0 | 0 | 0 | 600 / 4 | 0 |
| Emergency late | 812 / 985 | 91, 0, 0, 0 | 1 | 1 | 600 / 4 | 0 |

Observe through at least the last offered message's deadline; absence
is scored as a miss. The personal disrupted run fails its zero-miss
limit. The emergency late run fails **both** zero-miss and zero-stale
limits. An otherwise valid and unseen old sequence is not a replay,
so the v1 receiver cannot fix lateness by its spent-state checks.
The result preserves rather than resolves H1.2's counterexample.
The endpoint does not know the simulator's times, nor does v1 acquire
a timestamp through this experiment.

## What the relay sees and what it can infer

The relay sees the full binary record, including context ID, direction,
sequence, offset, length, ciphertext and dummy tag, ingress/release times,
and record boundaries. It knows its own schedule, which observed record
it releases, duplicates or drops, and can correlate records by context
and byte equality, and see public allocation indicators. The personal
run has equal 160-byte ciphertexts and one-hour spacings; the emergency
run has three 120-byte ciphertexts spaced 15 seconds apart followed by
one 240-byte ciphertext about one hour into the day. Those patterns
distinguish these two *known synthetic scripts*. If a relay knows the
B2.1 alternatives, they give different likelihoods or even exclude one
script, without examining ciphertext content. Without such prior
knowledge they are patterns, not evidence of a particular message,
urgency, identity or actual emergency. Context IDs are public opaque
handles, not authenticated peer names to the relay.

The relay can compute its own retention delay; only under the explicitly
modeled ingress-at-generation and release-at-arrival assumptions can
it infer the simulated transport age, and only if it knows the deadline
can it call that transport late. It receives no acceptance verdict,
display, displayed content, remaining budget, or acknowledgment, so it
cannot establish a successful display, comprehension or action. In a
real asynchronous path, ingress time need not be generation or creation
time, release does not imply receipt or presentation, and processing,
clock uncertainty, network faults and recipient behavior introduce
additional uncertainty. This experiment measures none of those.
[F3.1](../proofs/transcript.md) considers a stronger relay granted actual
comparison feedback and conditions on a send script; C2.2 illustrates
how learning a script through observable timing and lengths can itself
disclose information before any such conditioning.

This is a finite serialized trial with fixed externally chosen schedules,
one direction, no cover traffic or semantic response, no external
transport, no true authentication, no reliable storage or physical time
measurements. Python object separation models the boundary, not process
isolation against reflection. Two-process independent authentication
remains C2.3, optional age semantics C4.5/C4.2, and actual operational
evidence outside the simulation. No timing or secrecy guarantee follows.
