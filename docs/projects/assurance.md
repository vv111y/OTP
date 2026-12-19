# V · Independent verification and releases

Can someone outside the implementation team reproduce each result and explain what it proves? Make failures, assumptions and incompatible component combinations visible before integration.

**Boundary.** Own reproducibility, cross-component tests, assurance records and release decisions. A passing test cannot substitute for an independent proof, physical measurement or security audit.

## V1 · Enable independent reproduction

Make the first experiment repeatable from a clean checkout.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| V1.1 | done | L1.2, B1.2 | [Clean-checkout reproduction](../../verification/reproduction.md) | Run the original allocation controls and capacity baselines from a clean checkout. Record revision, Python version, commands, expected observations, discrepancies and untested assumptions. |
| V1.2 | done | V1.1 | [Reproduction claims](../../verification/claims.md) | Map each claim in that report to its evidence, owner, remaining assumptions and a falsifying observation. Include an explicitly unsupported claim. |

## V2 · Test component boundaries

Validate the composition separately from each contributor's unit tests.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| V2.1 | done | V1.2, A3.2, C2.3 | [Independent reproduction](../../verification/interoperability.md) | Independently reproduce an accepted frame and refusal. Confirm a cross-direction substitution is rejected and the observer cannot alter allocation. |
| V2.2 | open | V2.1, F3.2, L3.3, H2.2 | `verification/failure-campaign.md` | Replay a lost response, stale snapshot, interrupted handoff and hostile relay on a named build. Map each failure to a requirement or leave it open. |
| V2.3 | done | V2.1, C4.6, C3.1, C4.3 | [Independent checks](../../verification/structured-boundaries.md) and [tests](../../tests/test_structured_boundaries.py) | Independently reproduce one accepted actual-tag structured message and one arbitrary-binary reconstructable file at a named revision, using independently computed expected bytes/accounting. Challenge genuine malformed inner content, edited tags, duplicate logical request with fresh frame, interrupted action and stale profile; reconcile each against core and application state. Stop and report discrepancies; no self-review of implementation. |
| V2.4 | done | V2.1, E3.3, L3.4 | [Independent handoff and restart checks](../../verification/software-fault-boundaries.md) and [tests](../../tests/test_software_fault_boundaries.py) | Independently reproduce composed synthetic provisioning and lifecycle faults on a named revision, including swapped or interrupted handoff, stale/mixed metadata, externally observed duplicate interval and safe halt on uncertainty. Verify observer cannot influence protected state; map controls to requirements and gaps. Not physical power-loss, erasure, or integrated V2.2 assurance. |

## V3 · Review and publish by component

Release research results even when an operational recommendation is withheld.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| V3.1 | open | V2.2, D3.4, H3.2 | `verification/review.md` | Identify independent reviewers, exact revisions and scope for mathematical, code, physical and usability review. Record unresolved objections and withhold unsupported assurances. |
| V3.2 | open | V3.1, B3.2, I3.2, C3.3, V3.3 | `verification/release.md` | Publish a per-use-case decision with test manifests, versioned sources, licenses, reproducible artifacts, limitations, withdrawal criteria and a security contact route. Separate experimental release from operational approval; use V3.3 as the software evidence manifest, not as substitute physical, usability or specialist review. |
| V3.3 | done | V1.2 | [Experimental software manifest](../../verification/experimental-release.md) | At a named clean revision after the offline assignments are resolved, independently inventory accepted experimental software artifacts, their source/license provenance, exact reproduction commands and observed results; run a representative positive and negative control not authored by the reviewer. Map unresolved, unavailable and withheld claims to the relevant tasks, with withdrawal criteria and security contact. Publish a research-only manifest even if a software branch is parked; do not claim operational clearance or complete V3.1/V3.2. |

[All subprojects](../../ROADMAP.md) · [Contribution guide](../../CONTRIBUTING.md)
