# Sprint 2 · Epoch dispatch pilot

Prepared against the [Sprint 1 baseline](../../PROJECT_STATE.md) after independent reviews of all 51 unfinished rows. This plan takes effect only when a maintainer starts Sprint 2. It does not extend Sprint 1 or schedule work. The [charter](../../PROJECT_CHARTER.md) remains the mandate.

## Approved queue

Run `python3 epochs.py docs/sprints/sprint-2.json` from a checkout of current main. The [machine-readable queue](sprint-2.json) contains priorities and the approved external prerequisite IDs, not task states. If an external prerequisite reopens, only affected tasks lose eligibility; a new dependency needs senior review. The [roadmap](../../ROADMAP.md) remains the source for each task's input dependencies, primary output and acceptance check.

The five epochs progress from recovery and workloads through core exchange, reference checks, metadata semantics and independent-process integration. The ordered IDs in the queue file are the only priority list.

Independent reserves cover synthetic storage tradeoffs, exhaustive XOR sharing and evidence correction. No later-wave dispatch until the current epoch's available work is resolved. Reserves can use otherwise idle slots, not displace higher priority assignments. If the same exchange interface is needed by two assignments, the supervisor owns any shared changes and serializes changes that would conflict.

## Release and ownership

- At each round recover authoritative main, CI, current issues and PRs. A supervisor alone claims the next unowned ready task for each of at most three workers; an active task still consumes a slot, including a task in a later wave when an earlier one reopens. Give each worker an ID, relevant inputs, disjoint output, acceptance check and stopping condition. The script only reports eligibility; it cannot claim or detect remote ownership.
- Advance when the current epoch has no ready or active entries because its tasks were merged, or genuinely parked with a reason and reopening condition in an issue. An unmet prerequisite stays unmet. The queue may release independent work in the next epoch while listing blocked entries; the supervisor must confirm the documented hold and actual merged states before dispatch. Never defer a feasible gap just to unlock the queue.
- A worker may not add tasks, change priorities, widen an interface or declare a dependency satisfied. Challenge premature deferral with one concrete permitted alternative. Stop repeated polishing, rehearsals and speculative prerequisites. Park a real blocker and switch to a reserve or a released independent task. Never retry without new evidence.
- Supervisor independently reproduces the acceptance checks, obtains separate security/interface review, reviews diffs against the charter, runs roadmap and offline tests, verifies proposed CI, then merges and reconciles states/issues. A reported result or open PR cannot release a dependency.
- End at the agreed sprint cutoff or when neither an approved epoch nor reserve has eligible work. Leave time for reviews. No automatic expansion, unsolicited follow-up tasks, or changes to the sprint deadline. Any amendment to the queue or a task boundary requires senior review and explicit evidence of its value.

## Task granularity review

Use one ID per independently reviewable output. Split into separate IDs when independent outcomes and files permit separate ownership; use ordered acceptance slices when one output shares state or schema. Both senior perspectives considered the full unchanged mandate; only the pilot tasks are approved for execution.

- **Refined now:** A2.2 has counterexample and recovery slices with named injection points; B2.2 uses three separate fixture slices in one schema; C2.1 separates sender and receiver checks; F3.1 fixes the observer and transcript boundary. A3.1 explicitly refuses empty v1 input (the original row was ambiguous); A3.2 requires a receiver integration witness. C4.1 now owns wire/profile representation; new C4.5 owns deadline/clock/recipient decisions in a second file. C4.2 needs both. This is a split of existing scope, not a new feature.
- **Retain as bounded units in this pilot:** D1.2 (two architectures only, no procurement), E1.2 (illustrative conditional entropy assumptions, not a measured source), C2.2 (one synthetic relay experiment), E2.1 (deterministic health controls), C2.3 (two processes and one reproducible transcript), C4.2 (unchanged core commit on semantic rejection), I2.1 (one matched synthetic storage scenario), R1.2 (small exhaustive domain plus negative control), F2.2 (one hypothetical correction).
- **Later decisions needed before release:** C4.3 needs separate ownership of negotiation and request/action/restart behavior; C3.1/C3.2 need a reviewed binary-over-text or separate envelope decision before file/media work, since v1 accepts strict UTF-8; C3.3 needs separate pairwise baseline and candidate membership comparison. D3.1–D3.2 and D3.4 need separate build and review slices; I3.2 per-use-case decisions; V2.2 independent failure witnesses and a consolidated manifest; V3.1 specialist review boundaries; V3.2 per-use-case evidence and a consolidated publication decision. No new task IDs until a senior review fixes those interfaces and outputs.
- **Outside this pilot:** H2, L3 and V2 depend on later integration or provisioning evidence. Physical/lab work (D2–D3, E2.2/E3.2, L3.2–L3.3, H2.2/H3.2 and measured B3.1) requires actual fixtures, evidence or participants as applicable. A simulation is not a substitute. Continue the remaining subprojects in a subsequent approved plan when their dependencies and evidence are ready. Do not narrow the charter or add quota-driven work.

## Evaluate the pilot

At close, compare against Sprint 1 using independently accepted deliverables and dependency gates unlocked, not task or test counts alone. Use existing PRs, issues and the project state to record meaningful versus partial outcomes, work rejected or reassigned for drift, retries of blocked work, time lost to idle slots or integration, and any task that actually needed additional management decisions. A good result is useful reviewed progress with fewer worker-selected detours; an exhausted queue is a valid stop.
