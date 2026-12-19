# F · Security foundations and threat research

What can an observer learn from the ciphertext alone, from a full exchange or from later device access? Maintain dated evidence on AI and quantum advances so that a theoretical result cannot silently become a claim about a deployed product.

**Boundary.** Own the assumptions, definitions and evidence register. Protocol teams supply their proposed guarantees. Independent reviewers test whether those guarantees survive composition.

## F1 · Define the claim

A reader can tell which guarantee applies before seeing a prototype.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| F1.1 | done | - | [Secrecy and authentication](../foundations.md) | Give the conditional posterior, distinguish deterministic expansion and bound an illustrative forgery budget. |
| F1.2 | done | F1.1 | [Threat model](../threat-model.md) | Separate the recorder, active relay, cloned state and compromised endpoint. Name the exposed assets in each case. |

## F2 · Track changing assumptions

A maintainer can revise an assessment when a result is confirmed, disputed or superseded.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| F2.1 | done | F1.2 | [December 2026 evidence register](../../research/evidence/cryptography.md) | Classify the three dated reports in the primer by evidence, affected property, uncertainty and a concrete trigger for reassessment. Link primary sources where available. |
| F2.2 | done | F2.1 | [Hypothetical correction and preserved evidence](../../research/evidence/revisions.md) | Replay one hypothetical correction. Preserve the previous judgment and identify which baseline comparison or decision must be revisited. |

## F3 · Evaluate whole transcripts

Publish a claim for one defined observation model and show where it fails.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| F3.1 | done | A1.2, A2.1, C1.2 | [Transcript claim](../../research/proofs/transcript.md) | Limit the first proof to the existing two-party v1 transcript and one explicit observer. Enumerate public fields, length, timing and verification feedback; separate conditioned prior knowledge from new observations. State independence and retry assumptions, then derive a conditional claim or reproducible counterexample. List excluded channels; no operational secrecy claim. |
| F3.2 | done | F3.1, C2.2 | [Metadata comparison](../../research/proofs/metadata.md) and [checks](../../tests/test_metadata.py) | Use two synthetic conversations to compare observations with and without length hiding. Separate prior inference from incremental leakage. |

[All subprojects](../../ROADMAP.md) · [Contribution guide](../../CONTRIBUTING.md)
