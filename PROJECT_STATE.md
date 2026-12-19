# Project state · 2026-12-18

**Research only.** No operational design has been cleared. The [charter](PROJECT_CHARTER.md) covers the full programme. This page records the evidence available so far.

## Evidence by subproject

| Work | What exists | What remains untested |
| --- | --- | --- |
| F1 · Foundations | [Conditional secrecy, dated context and authentication limits](docs/foundations.md) and [threat model](docs/threat-model.md) | A claim covering the physical implementation and excluded channels |
| F3.1 · Transcript | [Conditional confidentiality argument](research/proofs/transcript.md) for one active relay, with [enumerated symbolic controls](tests/test_transcript.py). Equal-length observations match across all 256 one-byte pads; public length distinguishes 54- and 55-byte records. | Adaptive application traffic, actual authentication, physical and side channels |
| F2.1 · Changing evidence | [Three December reports](research/evidence/cryptography.md) classified by source, property, uncertainty and reassessment trigger | Independent access to the undisclosed findings and review of the public theory claim |
| B1 · Capacity | [Reproducible estimates](docs/capacity.md) for text, voice, video and files. The two-way example exhausts authentication material first. | Physical entropy throughput, media life, cost and actual traffic |
| B2.1 · Text demand | [Personal, team and emergency profiles](workloads/messages.json) with [pairwise accounting](tests/test_workloads.py) and [receiver checks](tests/test_profile_receiver.py). All 2,292 frames fit the [three baseline cycles](docs/capacity.md#text-profiles-across-a-refill-cycle). One invalid check can block the emergency follow-up with a four-attempt cap. | Operational attempt budgets, actual provisioning costs, delivery times, loss and retries |
| L1 · Allocation | [Between-call recovery experiment](docs/01-allocation.md) with positive and negative controls | Physical persistence and reliable erasure |
| L2 · Live copies | [Four-step counterexample](experiments/lifecycle/live.py) and [emission comparison](experiments/lifecycle/emission.py) with [bounded search](research/lifecycle/live-results.md) | Recovery after refusal, hardware behaviour and longer schedules |
| A1 and C1 · Text frames | [Byte layout and 56-byte example](specs/communications/envelope.md) with [acceptance rules](specs/authentication/acceptance.md) and [codec tests](tests/test_codec.py) | Implementation of authentication and durable receiver behaviour |
| A2.1 · Symbolic receiver | [Receiver](experiments/authentication/receiver.py) and [tests](tests/test_receiver.py) accept all six orders of three disjoint frames. Two bad tags can exhaust two attempts while leaving the range unused. | Restart, rollback and lifetime budget enforcement across contexts |
| A2.2 · Restart | [Restart witness](research/authentication/restart.md): a trusted stale snapshot accepts the frame twice and restores an exhausted debit. The comparison preserves modeled durable debit and atomic spent records through all five specified crash points; uncertain writes halt. | Physical persistence, reliable trust signal, actual authentication and application-level duplicate meaning |
| A3.1 · Tag vectors | [Five frozen cases](research/authentication/vectors.md), including 1- and 4,096-byte ciphertexts, changed offset/tag and structural empty refusal. Three independent calculation paths match the padded-input Toeplitz and mask values. | Reference generator/verifier, receiver integration, actual independent secrets and persistence |
| C2.1 · Synthetic exchange | [Executable two-way XOR exchange](reference/communications/exchange.py) and [10 focused checks](research/communications/exchange.md): disjoint direction/purpose pools, immutable retry, committed local decision, abandoned allocations and exhaustion. | Actual authentication, separate processes, real entropy, durable provisioning and transport |
| C2.2 · Opaque relay | [Matched relay trials](research/communications/relay.md) with exact byte identity, delay/loss/duplicate/reorder and local score. Personal 852-byte aggregate in/out despite 2 misses and 1 stale display; emergency identical received bytes/decisions at 90 vs 91 s, but latter misses and displays stale. | Independent processes, physical network timing, recipient behavior and real authentication |
| C4.1 · Message profile | [Canonical inner UTF-8 spec](specs/communications/message-profile.md): immutable provisioned context/profile binding, bounded fields, extension handling and time units; [size witness](tests/test_message_profile_spec.py) confirms 4,076-byte content-only limit inside 4,096-byte v1 payload. | Actual parser, age/recipient policy, negotiation, structured integration |
| B2.2 · Media workloads | [Shared count fixtures](docs/media-workloads.md) cross-check file, voice and video against the calculator. With assumed 400 GB data/50 GB auth per direction, 1/66/6 complete days; reverse voice fails its 1% loss limit. | Binary profile/transport, deadline, control traffic, measured quality and replenishment |
| D1.2 · Device options | [Single controller vs separate trusted UI and engine](hardware/design/parts.md), matched component/power/cost assumptions and test/rejection criteria. | Concrete part choice, price, power, physical confinement and persistence; D2 requires bench evidence |
| E1.1 · Entropy sources | [Oscillator and photon models](research/entropy/sources.md) with a predictable stream that passes two health checks | Measured conditional entropy, device behaviour and throughput |
| E1.2 · Entropy budget | [Illustrative calculation](research/entropy/budget.md): hypothetical 100,000 input bits, conditional bound 41,246 bits after selection/disclosure, 5,139 output bytes at TV at most 2^-68 assuming a fresh independent uniform seed. | Source/seed validation, composition and throughput; zero physical credit |
| D1.1 · Device boundary | [Provisioning, message paths and failure responses](hardware/design/data-flow.md) | Physical isolation, debugging controls, update and power-loss behaviour |
| H1 · Endpoint exposure and decisions | [Nine exposure tests](research/endpoints/exposure.md) and [six operator decisions](research/endpoints/decisions.md). A [delayed first alert](research/endpoints/decisions.md#first-delivery-can-already-be-late) displays at 91 seconds despite a 90-second deadline. The current model fails the emergency profile. | Trusted age evidence, desktop and mobile observations, malicious-host concealment and usability |
| V1 · Reproduction | [Allocation and capacity transcripts](verification/reproduction.md) at `75d8cd6` and [claims, assumptions and falsifying observations](verification/claims.md). The voice example reaches its authentication limit after 15,625 days. | Physical durability, traffic assumptions and other environments |
| R1.1 · Archive recovery | [Custody matrix and corrupted-share example](research/recovery/failure-matrix.md) | Share validation, real backup dependencies and reconstruction environment |
| I1.1 · Comparisons | [Application hypotheses](docs/applications.md) with alternatives and ways to challenge each | Matched field measurements or recommendations |
| I1.2 · Protocol properties | [Signal, hybrid SSH and WireGuard comparison](research/infrastructure/properties.md), including an optional per-peer secret | Negotiated deployments, operational recovery and metadata measurements |

The [architecture](docs/architecture.md) is a proposal. There is an in-process synthetic text exchange, not an operational messenger; no working entropy device or key recovery utility. The [roadmap](ROADMAP.md) lists independent entry points for these and other research areas.

## L1 result

With a counter stored in a sender backup, restoring that backup can release the same interval twice. In the comparison model, the sender and all its copies use one ledger that never goes backwards. A crash after a committed reservation wastes capacity. A crash after output can still cause duplicate delivery on retry even when positions differ.

Run `python3 allocation.py` to see the same sequence with both designs. The backup was made before any send. Each request needs three positions.

| Event | Local counter in backup | Independent ledger |
| --- | --- | --- |
| First output | [0, 3) | [0, 3) |
| Restore backup and retry | **[0, 3) reused** | [3, 6) |
| Crash after reserving | [3, 6) discarded | [6, 9) discarded |
| Retry | [6, 9) | [9, 12) |

## L1 verification

Run `python3 -m unittest discover -s tests -v`. The initial seven tests include these checks.

- Enumerate 4,096 four-event schedules over save, restore, clone, send, peer send and three crash points. At each of 16,384 steps, compare the independent ledger cursor and output to expected values and check the released intervals. The modeled capacity is six positions. Sender requests consume two and peer requests consume one.
- Run 64 reservations across two cloned senders using a thread pool. This exercises contention without exhaustively exploring thread interleavings.
- Check exhaustion, invalid inputs, unavailability and retry after interruption.
- Require the observer to catch reuse after rolling back either the local counter or the independent ledger itself. Both are deliberate negative controls.

## L1 trusted assumptions

The lock in `Ledger.reserve` serializes cursor changes in one Python process. The assignment to `cursor` stands in for a successful durable commit before output. Choosing which Python object survives a restore models durability. No disk or secure element is involved. The observer keeps all released intervals across restores and cannot influence the allocator. All snapshots occur between calls and carry no live reservation.

## L2 results

Run `python3 -m experiments.lifecycle.live`. Sender A reserves `[0,3)`, copies its pending state to B, then A and B each use that range for a different operation. The external observer detects both uses while the shared cursor stays at 3. In this model four steps are necessary from empty slots. Only reservation creates a permission, only copying duplicates it and each fresh output consumes one copy.

The slot holds an interval before the operation is chosen. A snapshot after an output can instead copy an immutable saved packet. Sending that packet unchanged is a retransmission. The observer checks this distinction against its own output history. A restart clears local slots and leaves the ledger and observer intact. The model does not infer these events from network bytes.

Run `python3 -m experiments.lifecycle.emission`. Copying the sender **after** an independent check duplicates its permission to emit. Marking the range spent at check time still allows two fresh releases. When the independent component owns both the claim and the release, the second attempt fails. This assumes serialized steps, disjoint reservations and a spent set outside the sender snapshot that cannot roll back.

The [failure controls](tests/test_emission.py) distinguish loss before visible output, which can waste the reservation, from a lost reply after release, when a sender can retransmit its saved packet until restart. Both can produce the same timeout.

Run `python3 -m experiments.lifecycle.search`. Through six events, the split design reused positions in 176 of 6,134 matched prefixes. Independent emission had zero observed reuses. Both passed an ordinary two-send control. The [decision and capacity accounting](research/lifecycle/live-results.md) separate losses from pending reservations. The search ends a path at either design’s first refusal. A hardware study must still test release during power loss and rollback.

## Sprint 1 closeout · 18 December 2026

- Research baseline: [PR #2](https://github.com/vv111y/OTP/pull/2) (`cc73e36`), 7/72 completed tasks and 19 tests. Research endpoint: [PR #36](https://github.com/vv111y/OTP/pull/36) (`712660f`), 25/72 completed tasks, 57 tests. The 18 added completed tasks cover every subproject; 19 merged research PRs include cross-component integration and independent reproduction. The evidence table above records the results and outstanding limitations, not an operational security approval.
- The live-clone, emission, authentication-bound and codec starting objectives are complete. The evidence preserves failures of split emission, verification-budget exhaustion and late first delivery. All starting issues closed. No open claims, holds or partial PRs at transition. No failing offline or main CI checks observed at close; the physical and operational gaps in the evidence table remain.
- Drift controls preserved real counterexamples, independent observers, reusable interfaces and explicit limits rather than replacing them with reassuring examples. [PR #37](https://github.com/vv111y/OTP/pull/37) clarified the sender metadata/coordination boundary. [PR #38](https://github.com/vv111y/OTP/pull/38) (`adf6001`) established the pilot queue and granular checks. Review caught ambiguous empty-vector requirements, reopening a prerequisite obstructing independent work, hidden active assignments and duplicate queue keys. The administrative transition baseline is 25/77 done, 9 generally ready, 65 passing tests; new planning tasks and tests do not count as Sprint 1 research completions.
- Close Sprint 1 early rather than fill the remaining time with marginal work. Compare actual reviewed outcomes and decision/idle time against this baseline after Sprint 2. No measured productivity benefit is claimed from the synthetic queue trial.

## Next decisions

- **Sprint 2 authorized on 18 December 2026.** Execute the [approved epoch pilot](docs/sprints/sprint-2.md) and reserve list, starting with A2.2, B2.2 and D1.2. Two independent planning perspectives reviewed unfinished tasks; C4.5 splits an existing requirement from C4.1. No research completion is claimed for planning. Wind down at 09:30 and review only at 10:30 on 19 December (America/Toronto).

- The [message and coordination plan](docs/coordination.md) now separates the core's replay and context checks from authenticated message metadata and optional negotiated policies. Senders may express validity and request responses. Recipients choose how to handle expired or time-uncertain information. C4 records the future specification, implementation and comparison tasks. Existing Sprint 1 evidence and priorities remain intact. The current v1 counterexample still fails the original emergency profile.
- **Epoch 1 accepted:** A2.2, B2.2, D1.2. Three disjoint workers, separate reviews of receiver/device/schema, supervisor reproduced demonstrations and checks. Review corrected D1.2 wording distinguishing a malformed command from a flaw in handling it; no reassignment, parked retry or task expansion. Media count validation rejects an active period longer than a day. 28/77 done and 79 local tests. No physical evidence or actual authentication claimed. Epoch 2 releases C2.1, F3.1, E1.2 after merge; A3.1 still needs F3.1.
- **Epoch 2 accepted:** C2.1, F3.1, E1.2. Three ranked assignments; separate reviews of the exchange, proof and entropy assumptions. Reproduced both directional vectors, 256-pad transcript distributions and exact integer entropy accounting. Corrected the joint independence condition for exogenous randomness in F3.1, the data-processing boundary in E1.2 and the independently calculated second-send XOR fixture in C2.1; no weaker tests, extra prerequisites, reassignments or reserves. 31/77 done and 91 local tests. Core is synthetic only; no cryptographic authentication, physical entropy or system approval. Upon merge, epoch 3 releases C2.2, A3.1 and C4.1. E2.1 is generally ready but remains ranked in epoch 4.
- **Epoch 3 accepted:** C2.2, A3.1, C4.1. Three ranked assignments, separate cross-reviews of relay, frozen vectors and profile. Supervisor reproduced byte/timing/decision evidence, all five vector outcomes using reversed-input bit parity and the grammar examples with a disposable independent check (6 valid/16 refused); sizing witness is not a parser. Corrected an absolute context-substitution claim to the conditional unauthorized-match bound under target-context independent material. No narrowed acceptance, extra task, reassignments, parked retry or reserves. 34/77 done and 101 local tests. No real authentication implementation or physical evidence. Upon merge epoch 4 releases A3.2, E2.1 and C4.5; C2.3 and C4.2 still depend respectively on A3.2 and C4.5.
- **D2.1** is outside this pilot and still requires a real disposable bench fixture; the architecture comparison supplies requirements only. **I2.1**, **R1.2** and **F2.2** remain approved reserves for idle slots. B2.2 supplies I2.2 input; network/storage/custody and the rest of the charter remain open, not automatically dispatched.

Run `python3 roadmap.py --ready` for the live dependency view and check issue ownership before claiming work.
