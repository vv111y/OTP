# Research roadmap

Choose a **subproject** by the question you can answer. A **milestone** describes a result worth reviewing. Each **task** has a stable ID, prerequisites, an output and a check a reviewer can perform. The linked tables are the versioned plan. GitHub issues coordinate current work.

## Subprojects and milestones

| Subproject | First milestone | Second milestone | Third milestone |
| --- | --- | --- | --- |
| [F · Foundations](docs/projects/foundations.md) | F1 Define secrecy and trust | F2 Track changing evidence | F3 Analyse observable transcripts |
| [B · Capacity and economics](docs/projects/capacity.md) | B1 Reproduce pad budgets | B2 Specify workloads | B3 Compare field costs |
| [E · Entropy and provisioning](docs/projects/entropy.md) | E1 Model physical sources | E2 Test health and throughput | E3 Rehearse offline distribution |
| [L · Pad lifecycle](docs/projects/lifecycle.md) | L1 Restore between sends | L2 Clone a live reservation | L3 Test storage and erasure |
| [A · Authentication](docs/projects/authentication.md) | A1 Bound acceptance risk | A2 Model replay and restart | A3 Check tags against vectors |
| [C · Communications](docs/projects/communications.md) | C1 Specify the envelope | C2 Exchange authenticated text | C3 Test files, media and groups |
| [D · Isolated hardware](docs/projects/device.md) | D1 Choose trusted components | D2 Run bench trials | D3 Reproduce a device build |
| [H · Endpoint security](docs/projects/endpoints.md) | H1 Map exposure and user decisions | H2 Measure relay leakage | H3 Test recovery under stress |
| [R · Key recovery](docs/projects/recovery.md) | R1 Model loss and theft | R2 Evaluate threshold custody | R3 Restore a dummy archive |
| [I · Infrastructure](docs/projects/infrastructure.md) | I1 Compare security properties | I2 Quantify storage and network costs | I3 Publish decision guides |
| [V · Verification](docs/projects/assurance.md) | V1 Reproduce baseline results | V2 Test component boundaries | V3 Review and publish findings |

**C4 · Message and coordination profiles.** A subsequent communications milestone studies extensible encrypted message metadata and optional negotiated coordination policies. See the [design direction](docs/coordination.md). This does not replace the existing text, media or group milestones.

## How the work fits together

**First software integration.** In the [live-copy experiment](research/lifecycle/live-results.md), a sender can copy permission to emit even after an independent check. The comparison model keeps the check and release together outside the sender snapshot. The [symbolic receiver](experiments/authentication/receiver.py) applies the [acceptance rules](specs/authentication/acceptance.md) to [v1 frames](specs/communications/envelope.md) in memory. Test restart and rollback (A2.2) before the two-party exchange (C2.1). The later two-process trial (C2.3) also needs the relay experiment and reference tag checks.

**Physical feasibility.** Source estimates, hardware design and endpoint exposure studies can start immediately. Use a disposable bench fixture before drawing conclusions about entropy rate, power loss or data remanence. The cost model consumes these measurements. A simulated counter cannot close a hardware milestone.

**Independent cybersecurity applications.** Recovery and infrastructure contributors can work on custody failures and comparison systems without waiting for a communications device. A separate recovery key may protect access to an archive. Never restore consumed pad material as part of that procedure.

**Independent review.** Reproduce evidence from a named revision. Identify which claims still depend on assumptions. A finding can be published on its own. Only a use-case recommendation needs the relevant reviews in the [charter](PROJECT_CHARTER.md).

## Find a task

```sh
python3 roadmap.py --check
python3 roadmap.py --ready
python3 roadmap.py L2.1
```

For example, **L → L2 → L2.1** means allocation and retirement → copy a live reservation → show the shortest duplicate-use trace. In this assignment the deliverable is a counterexample. The competing emitter belongs to L2.2 and broader enumeration to L2.3.

An `open` task becomes ready when all of its listed prerequisites are `done`. `active` means someone is working on it. `hold` records a dependency that cannot be satisfied by another row, such as unavailable equipment or a failed design assumption. Record the reason and reopening condition in the associated issue. A milestone is complete when its checks have been met and all its rows are done.

Managed sprint queues add approved priority lists on top of this readiness graph: [Sprint 2 (closed)](docs/sprints/sprint-2.md) and [Sprint 3 (all remaining tasks, execution not yet started)](docs/sprints/sprint-3.md). Run `python3 epochs.py docs/sprints/sprint-3.json` for the complete next queue and explicit resource gates; use it for dispatch only when that sprint is explicitly started. The supervisor must verify and record any resource confirmation before claiming gated work. A time window is not a completion criterion.

The queue reports dependency readiness. Check [current issues](https://github.com/vv111y/OTP/issues) for work in progress before starting. The reader runs offline and does not assign work. See [coordination instructions](CONTRIBUTING.md) and [component interfaces](docs/architecture.md).
