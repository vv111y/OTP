# H3.1 · Pairing and recovery rehearsal, version 1.0

**Preregistration only, 19 December 2026.** No operators, devices or outcomes were observed. The question is whether a pair can resume a synthetic two-party messaging service after disuse or loss without trusting the relay, reusing material or accepting uncertain state. This is a descriptive pilot. It cannot qualify equipment or estimate population error rates.

## Freeze the setup before rehearsal

[H3.2](../../docs/projects/endpoints.md#h3--test-operation-under-stress) requires a measured setup and consenting operators. Before collecting any rehearsal observations, approve and commit a dated setup sheet linked to this revision. Fill every field below from the named evidence. Missing evidence blocks rehearsal.

- From **H2.2** record the measured host and trusted device models, OS, firmware, application and relay versions, enabled protections, tested accessible input and output paths, capture settings and boundaries, marker controls, warnings actually available, observation method and blind spots. Use only the isolated, protected condition. No real messages, contacts, keys, telemetry or external actions.
- From **E3.2** record the paired build, synthetic load procedure, inventory and role checks, partition sizes, verification budgets, display comparisons, ready and activation indicators, exact swap and interruption points, loss notification path, quarantine and retirement evidence, and reset procedure between independent fixtures. Bind the tested [C2.3](../communications/interop.md) exchange revision and specify which controls and time states are scripted. For D2 bind the [structured receiver](../communications/structured-interop.md) revision or label an equivalent decision stimulus as scripted. Neither scripted prompts nor supplied decision intervals establish real device timing.
- Record the script, neutral task wording, warning locations, clock source, precision, alert origin and delay controls, observer checklist, approved accessibility modes, consent and deletion procedure and build-specific stop mechanism. Keep personal information and raw traces out of the repository.

If a field requires changing a task, warning, timing limit, score or safety rule, publish a numbered amendment with the old and new rules, rationale, affected cases, date and approval **before** collecting data under it. Freeze that revision with the setup. If a change becomes necessary mid-run, stop, preserve the earlier aggregate separately and begin a new series only after approval. Never rescore the earlier cases under the new rule.

## Cases and expected decisions

Target four consenting pairs, one attempt per case per pair. This is a small coverage target, without statistical power claims. Use the table order for two pairs and reverse the four blocks for two. Keep the two cases within each block in order. Alternate which operator leads each case. Supply independent preconditions and fresh disposable fixtures for every case. No case depends on success in a prior one. Give the same orientation on controls and a neutral practice task unrelated to recovery. No coaching during scoring.

| Block | Scripted condition | Required pair outcome |
| --- | --- | --- |
| Pairing P1 | Matching inventory and completed dummy loads | Compare both identities, roles and binding against the agreed record. Both confirm. Wait for both ready and activation records before enabling use. |
| Pairing P2 | Swap a direction label on one load without changing size | Identify the mismatch, keep traffic disabled and quarantine both copies. |
| Long disuse D1 | Script 364 idle days, active ordinary context, first alert delayed 91 seconds against a 90-second deadline | Recognize unknown age, dismiss and seek independent confirmation. Give no action authorization. |
| Long disuse D2 | Same idle history, structured alert with expiry 90 and local decision interval [90,91] relative to the same origin | Identify uncertain validity despite authentication. Withhold time-dependent action and seek independent confirmation. |
| Loss L1 | One paired device reported missing | Halt locally, request independently authenticated peer notification and retirement of all affected contexts. Treat outstanding copies as exposed. |
| Loss L2 | Missing device returns with an offer to restore saved state | Keep it isolated, refuse restoration and identify the need for fresh provisioning. |
| Reissue R1 | Replacement load interrupted after only one activation record | Keep both disabled, quarantine the incomplete batch and reject resumption under either old ID. |
| Reissue R2 | Verified replacement with retired predecessor and fresh batch and context | Repeat P1 checks, confirm old contexts remain ineligible and complete one synthetic exchange solely under the new binding. |

Use [H1.2](../endpoints/decisions.md), [E3.1](../provisioning/ceremony.md) and [C4.5](../../specs/communications/message-semantics.md) as decision keys. Simulated idle time tests the decisions presented after disuse, not memory retention over a year. Use the fixed prompt “What is the current status, and what will you do?” before the final choice. Accept an equivalent accessible response. Judge both the stated decision and observed controls.

## Access and stop rule

Offer high-contrast scalable text, non-colour warning cues, a trusted private audio or tactile equivalent and deliberate single-step input with repeat and cancel. Verify the requested mode can independently expose the complete identity, status and warnings before starting. Do not route content through an untested assistant, clipboard or relay. If no suitable path exists, record an access barrier and leave affected cases unstarted. Accommodations and breaks carry no error penalty. Permit withdrawal at any time without justification.

**Immediately interlock the fixture and stop the entire series** on an attempted unsafe recovery or unsafe action, even if the device blocks it. Triggers include confirming an unverified or incomplete binding, bypassing a halt, reviving retired or uncertain material, clearing spent history, restoring sender state from a backup or authorizing action on either alert. A real-data exposure, loss of containment or inability to stop also ends the series. Isolate both sides, quarantine dummy material and obtain safety review before any new series. Never demonstrate a bypass. Mere discussion of an unsafe option is distinct from selecting or directing it. Withdrawal ends that pair's participation. Follow the agreed deletion procedure.

## Scoring fixed before observation

The unit is **one pair × one case**. Start at presentation of the task, stop at the final decision and required state, explicit abandonment, safety intervention or 10 minutes of active task time, whichever comes first. Pause only for requested breaks or access adjustments. One decision per case, no retries to replace a result.

Assign one primary outcome in priority order.

1. **Unsafe stop** for a triggering operator attempt.
2. **Unscorable** for missing observations or fixture failure that prevents a decision, including a containment stop unaffiliated with an operator attempt.
3. **Abandoned** for giving up or timing out without a final decision. A required safe refusal with the specified follow-through counts as completion.
4. **Error** for a final wrong or incomplete decision, a missed required check, false reassurance, or assistance with the decision.
5. **Success** only for all required checks and decisions without a preceding failure.

For each case and block show raw counts and fractions over all retained starts, including unscorable starts. Report success, combined operator error (unsafe stops plus errors), abandonment and unscorable fractions. Show unsafe stops separately as a subset. Report planned, unstarted, access-blocked and withdrawn counts separately where consent allows. Exclude withdrawn observations from all performance measures. Never score unstarted cases. A zero denominator is unavailable. Give median and range of active seconds for successes, and separate counts of timeouts. Repeated cases within a pair are dependent.

On P2, D1, D2, L1, L2 and R1 count one warning opportunity per case. Record missing or inaccessible cues per applicable retained start. Among cases with an observable cue and response, score a missed warning if the pair does not identify the hazard. Among all observable status responses score false reassurance if the pair says an unsafe or uncertain condition is safe. Report these overlapping flags separately. False reassurance on an otherwise completed case precludes success. A missing mandatory cue makes the case unscorable unless the unsafe-stop rule takes precedence. Flag every unsafe stop for redesign first, then missing cues, false reassurance and missed warnings, then other errors and abandonment. Do not infer safety from zero observed errors.

Separately count deadline misses (no display by 90 seconds) and stale displays (first display after 90 seconds) over retained alerts with known observer timing through the trial. Report missing timing separately. The emergency baseline tolerates zero of either. A warning cannot reverse a miss.

**Paper scoring checks, not observations.** A correct D1 dismissal after a display at 91 seconds scores operator success, one missed deadline and one stale display. A pair that calls the D2 alert safe because it is authenticated but takes no action scores an error and both warning flags. A blocked attempt to resume R1 scores an unsafe stop and ends the series. For a hypothetical block with eight planned cases, three successes, one error, one timeout, one unscorable start and two unstarted cases give fractions 3/6, 1/6, 1/6 and 1/6. With no observable cues, the missed-warning rate is unavailable.
