# H · Endpoint security and human factors

Can a person keep plaintext out of an untrusted operating system and make safe decisions when a device fails? Study malicious hosts, legitimate OS features, human error and accessibility together.

**Boundary.** Own leakage tests, operator procedures and observable decisions. Use fictional identities, disposable markers and consented lab studies. No collection of real conversations or personal telemetry.

## H1 · Map exposure paths

For each exposed surface, define the trusted component and the limit of the proposed control.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| H1.1 | done | F1.2 | [Endpoint exposure tests](../../research/endpoints/exposure.md) | Map screen capture, input methods, accessibility, assistant context, notifications, clipboard, logs, crash reports and backups to a synthetic marker test. Include one platform-specific control and its limits. |
| H1.2 | done | H1.1, D1.1 | [Operator decisions](../../research/endpoints/decisions.md) | Sketch what a user sees for unknown identity, new device, invalid tag, low capacity, unavailable storage and a stale alert. Distinguish safe cancellation from retry. |

## H2 · Exercise an untrusted relay

A negative control shows that the marker test can actually notice exposure.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| H2.1 | done | H1.2, C2.2 | [Marker trial](../../experiments/endpoints/markers.py) and [observations](../../research/endpoints/markers.md) | Detect a deliberately logged dummy marker. Check clean relay traces and record which physical or OS surfaces remain unobserved. |
| H2.2 | open | H2.1, D2.2 | `research/endpoints/bench.md` | Exercise the chosen desktop or phone in a controlled lab. Record exact versions, consent, capture settings and observations with protections enabled and disabled. |

## H3 · Test operation under stress

Publish a usable recovery path and explicit failure criteria for one scenario.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| H3.1 | done | H1.2, E3.1, C4.5 | [Preregistered protocol](../../research/usability/protocol.md) | Predefine success, error and abandonment measures for pairing, long disuse, loss and reissue. Include accessibility and a stop rule for unsafe recovery. Preregister a fixture-agnostic protocol and scoring rubric before participant observations; specify actual setup parameters to fill in from H2.2/E3.2 before rehearsal. Any necessary change requires a versioned amendment before data collection. No participant evidence is claimed. |
| H3.2 | open | H3.1, C2.3, H2.2, E3.2 | `research/usability/results.md` | Run a dry rehearsal with synthetic messages on the measured setup with consenting operators, applying H3.1 preregistered measures. Record aggregate outcomes, missed warnings, false reassurance and redesign priorities. State the limits of the sample. |

[All subprojects](../../ROADMAP.md) · [Contribution guide](../../CONTRIBUTING.md)
