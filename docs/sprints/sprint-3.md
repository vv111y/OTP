# Sprint 3 · Deeper finite queue

**Planning approved; execution not started.** Prepared 19 December 2026 from the reviewed Sprint 2 endpoint [PR #51](https://github.com/vv111y/OTP/pull/51) (42/77 tasks done, 148 tests). Sprint 2 exhausted its five epochs and three reserves (17 accepted tasks) at 01:40:54 Toronto, well before its planned wind-down. Its research history, approvals and cutoff are unchanged. This is the queue for a subsequent explicitly started sprint, not an extension of Sprint 2. Set any execution interval and review cutoff separately.

The [charter](../../PROJECT_CHARTER.md) remains the mandate. The [task registry](../../ROADMAP.md) owns dependencies, outputs and acceptance checks. This plan names **33 ranked assignments in eight epochs and three independent reserve assignments** (36 total, more than twice the Sprint 2 queue). Nineteen new rows clarify substantial independently reviewable deliverables or fill specific integration gaps; the 42 existing completed rows are unchanged. Seventeen pending rows are ranked or reserved; all 18 other outstanding rows remain in the roadmap. These are not work-hour estimates and no physical task is counted as an offline assignment.

## Ranked waves

The [machine-readable plan](sprint-3.json) is authoritative for order. Within a wave fill up to three slots in rank order; waves with more than three tasks provide further predetermined work as slots become available. Independent reserves use spare slots only.

| Epoch | Ordered assignments | Result |
| --- | --- | --- |
| 1 | V2.1, C4.6, E3.1 | Reproduce the existing independent-process exchange; compose the actual tag path with structured metadata; establish an offline pairing contract |
| 2 | C3.4, C4.7, R2.1, E1.3, I2.3 | Fix binary profile compatibility, negotiated profile state, threshold selection, synthetic seeded conditioning and reusable network accounting |
| 3 | C3.1, C4.8, E3.3, I2.4 | Exercise binary file/loss accounting, response matching, dummy paired manifest and site-tunnel workload |
| 4 | C4.3, C3.5, L3.1, I2.5, R2.2, E2.3 | Compose action/restart semantics, voice traces, storage contract, onward-web workload, conditional threshold witness and health/extraction integration |
| 5 | C3.2, L3.4, I2.2, R3.1, C3.6, I3.3 | Replay matched media, storage faults, network comparison, conditional recovery procedure, pairwise fan-out and communication decision criteria |
| 6 | C4.4, C3.3, I3.1, R3.2, V2.3, B2.3 | Compare coordination and group outcomes, conditional isolated hybrid/restore experiments, independent composed-code reproduction and encoded workload budgets |
| 7 | V2.4, I3.4 | Independent provisioning/lifecycle fault reproduction and conditional remote-access decision guide |
| 8 | I3.2 | Conditional archive and matched cross-use-case decision matrix |
| Reserve | H2.1, F3.2, B3.3 | Independent relay marker detection, metadata leakage comparison and parameterized replenishment logistics |

Do not call the reserve list a second unlimited backlog. A worker may only take a released, ready, unclaimed row. There is no quota requiring another task after every merge.

## Granularity and interfaces

Two separate senior planning perspectives reviewed the Sprint 2 endpoint and the remaining mandate. These decisions govern the task boundaries; implementers cannot expand them.

- C4.6 closes the real interoperability gap between C2.3 actual reference tags and C4.2's symbolic in-process message adapter. The message decoder must run in the trusted receiver, not the untrusted parent/relay, after authenticated commit and before presentation. Preserve immutable provisioned context mapping and ordinary text; do not change v1 framing, tag input or acceptance order. C4.7 and C4.8 independently model negotiation and request matching; C4.3 retains the original complete acceptance surface, integrating application duplicate, interruption and uncertain action handling. Require separate review of their shared producer/consumer contracts; a modeled state transition is not durable or exactly-once execution.
- C3.4 freezes a bounded canonical base64-inside-strict-UTF-8 binary profile in a newly provisioned context to preserve the existing v1 envelope and avoid rebinding any text or structured context. Workers cannot silently introduce an outer v2 format. If the bounded profile cannot satisfy the stated contract, report the incompatibility and alternative for senior review. C3.1 verifies arbitrary bytes/file completion/cancellation with real reference tags; C3.5 supplies reusable trace replay and voice evidence; C3.2 retains matched voice and video acceptance, using the common trace accounting. C3.6 supplies pairwise fan-out before C3.3's membership/attribution comparison. None claims live network QoS or group security.
- E1.3 and E2.3 produce a reusable synthetic extraction/conditioning and quarantine witness, not estimates of true entropy. E3.1 owns ceremony specification; E3.3 validates dummy handoff state; L3.1 specifies storage and fault boundaries, L3.4 tests these in software. E3.2 and L3.2 remain real evidence gates. B2.3 checks actual encoding/traffic counts, B3.3 supplies a reusable logistics calculator; B3.1 still requires measured throughput.
- I2.3 owns a reusable shared count schema and the administrative workload; I2.4 and I2.5 use it independently on site-tunnel and onward-web scenarios. I2.2 retains matched comparison and cross-hop accounting. I3.3 and I3.4 are separate useful decision guides that can finish even if the archive path fails; I3.2 retains the original full cross-use-case acceptance. Do not invent new network protocols or test external systems.
- V2.3 and V2.4 are independent checks of the *new compositions*, not repeated unit-test rehearsals. The evaluator must not have authored the code under examination. The original V2.2 still requires the full integrated physical campaign and V3 retains independent specialist review.
- Keep R2.1–R3.2 bounded by the vetted-candidate, dummy-key and dummy-archive contracts. No novel threshold implementation, no reconstructed spent pad, no simulation passed off as actual archive restoration.

Separate outputs in the roadmap are ownership boundaries, not mandatory file layouts for adjacent tests and evidence. Shared code, formats, registry and state changes are integrated by the supervisor. Where producers and consumers share an API, obtain agreement with a positive and incompatible example; sequence changes rather than racing on one file.

## Conditions and exclusions

The offline queue is a ceiling, not a guarantee of 36 executable assignments. Thirty entries require no new lab equipment or successfully selected external executable/library as a prerequisite; R2.1 itself still requires public source evidence. Six have additional contingency: R2.2, R3.1 and R3.2 need a genuinely vetted and accessible threshold candidate, and R3.2 needs an actual approved dummy-archive encryption/restore fixture; I3.1 and I3.4 require a supported isolated hybrid loopback fixture; I3.2 needs both accepted paths. R2.1 may legitimately complete with candidate rejection. If no vetted accessible candidate qualifies, reconcile R2.2 to hold with the specific reopening criterion at that merge (the eligibility reader cannot infer rejection from a completed row). An unavailable hybrid fixture likewise parks I3.1 before dispatch; never mark it done without the actual loopback result. Probe permitted alternatives once, pin inputs and evidence, then park with a reason and reopen criterion if unsuitable or unavailable. Do not download or execute unreviewed dependencies merely to keep workers occupied. Local software/permissions must be reconfirmed at dispatch. An independently reviewed interface refusal can also park downstream tasks.

| Not offline-dispatchable under this plan | Required evidence or gate |
| --- | --- |
| D2.1, D2.2, D3.1–D3.4 | Real disposable board and measured commit/refusal, constrained I/O and reproducible reference build with physical and independent review |
| E2.2, E3.2 | Measured source/throughput and real disposable pairing rehearsal with operators |
| L3.2, L3.3 | Actual power-cut, persistence and medium sanitization observations; not synthetic fault results |
| H2.2, H3.1, H3.2 | Controlled endpoint lab and actual operator/participant evidence with consent; H3.1 follows the real lab/provisioning inputs |
| B3.1, B3.2 | Measured usable entropy rate, matched media/network comparisons and cost inputs |
| V2.2, V3.1, V3.2 | Full integrated boundary evidence (including physical and human/operational inputs where required), separate specialists and per-use-case review |

All 11 subprojects remain in scope and the original physical acceptance checks remain. A later bench sprint requires separately authorized gates and real fixtures; do not claim a hold has met a dependency. The reserve experiments are software-only. No operational deployment, real secrets or personal data.

## Release protocol and measurement

1. Recover authoritative main, task rows, issues, PRs, ownership, CI and prior progress. Check `python3 roadmap.py --check`, `python3 epochs.py docs/sprints/sprint-3.json --check` and `python3 epochs.py docs/sprints/sprint-3.json`. The script reports eligibility, not approval or remote claims. Begin V2.1, C4.6, E3.1 if eligible/unclaimed. Never claim work while a preceding supervisor is integrating.
2. Three managed workers maximum including all still-active claims (even reopened or later-wave work). One ID, inputs, disjoint primary output, exact acceptance and stopping condition per worker. Once the current wave has no eligible or active entries, verify merged state or a documented genuine blocker before releasing the next. A hold/pending dependency does not satisfy it. Check the ranked queue before every reserve assignment. A failed prerequisite must not prevent later *independent* ready entries from progressing when the earlier wave is genuinely resolved.
3. Before dispatch and merge, compare against the charter, original acceptance and prior evidence; correct overreach, weakened checks, hidden coupling, synthetic evidence mislabeled as physical, premature deferral or marginal polish. Obtain separate security/interface review, reproduce acceptance, run roadmap/epoch checks and the full offline suite, then verify proposed CI before merge and confirm actual main CI. Only the supervisor reconciles shared state and issues. Stop on scope, evidence, or reviewed completion, not an arbitrary task count.
4. Track accepted tasks and dependency gates rather than test/PR counts alone, actual observable claim/merge times, integration wait, idle slots due to dependencies, true blockers vs queue exhaustion, and decisions escalated to a senior reviewer. No invented worker-hour or speedup metrics. At next sprint authorization specify its time window and cutoff; finish reviews without launching long work at wind-down. Stop dispatch when the finite queue is exhausted or no approved independent work remains. Do not automatically extend the sprint.

This deeper queue is a planning commitment only: do not treat the 19 additional rows or their validation tests as research progress.
