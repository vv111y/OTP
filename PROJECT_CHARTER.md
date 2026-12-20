# OTP research charter

**Public, source-available research and engineering · Founded 18 December 2026 · [MITNC-1.0](LICENSE)**

## Mission

Develop, implement and independently evaluate ways to protect communications and critical secrets when an adversary can record traffic today, make better predictions about people and eventually overcome some computational assumptions. Ask which parts of a system can offer information-theoretic guarantees, what has to be trusted to obtain them and when established computational alternatives give better protection in practice.

The project will publish reusable software, open hardware designs, protocols, proofs, counterexamples, experiments and operational guidance. A useful outcome can be a device, an independently usable component, or evidence that a proposed application is a poor fit.

## What belongs in the project

1. **Foundations and changing threats.** Track verified developments in AI-assisted security research, quantum computing and cryptography. Separate assumptions and theoretical results from demonstrated effects on deployed systems. Explain what perfect secrecy covers when observers know the context. Quantify integrity and freshness separately.
2. **Pad supply and lifetime.** Study physical randomness, conservative entropy estimates, conditioning, continuous health checks, offline generation, trusted distribution, replenishment and chain of custody. Test capacity and cost from short texts to sustained media. Design for unique use, rollback resistance, reliable retirement and the limits of secure erasure.
3. **Communication systems.** Build reference software and interoperable prototypes for authenticated messages, alerts, files, voice and video. Compare direct exchange, delayed delivery and untrusted relays. Start with a pair who can meet in person. Extend the study to small groups, changing membership and emergency use after long inactivity.
4. **Dedicated devices and human operation.** Pursue a minimal, auditable device with dedicated input and display, physical entropy, hardware-enforced allocation and offline provisioning. Evaluate the boundary with a networked phone or computer, including OS assistants, logs, screenshots, backups and updates. Test what people can actually verify and how they recover from mistakes.
5. **Cybersecurity beyond messaging.** Study key custody, offline recovery and threshold sharing separately from data encryption. Evaluate storage, remote administration, VPNs and general network traffic. Compare pure pads, independently provisioned symmetric secrets, post-quantum key establishment and hybrid systems. Identify how a product or operator could use each finding.
6. **Assurance and public release.** Publish reproducible evidence, including failures, uncertainty and cost. Seek independent mathematical, implementation, hardware and usability review. Report the conditions under which an adversary could still learn content, impersonate a sender or prevent delivery.

The [roadmap](ROADMAP.md) gives each subproject its own milestones. The [applications study](docs/applications.md) lists hypotheses and evidence that could reverse them.

## Design principle

Keep the cryptographic and pad-lifecycle core small and stable. Build extensible authenticated messages above it, with optional coordination protocols that communicating actors can agree on and evolve independently. Participants can choose expiration, acknowledgment, challenge-response and other application policies without altering the underlying secrecy and integrity requirements. Study human-to-human, machine-to-machine and agent-to-agent coordination within the existing communications and cybersecurity programme. See the [layer boundaries](docs/architecture.md#protocol-layers).

## How we decide whether to proceed

Each proposal identifies the protected asset, participants, attacker access, expected secrecy lifetime, replenishment interval and maximum tolerable cost and downtime. Compare like workloads and failure conditions. Set thresholds before testing. Evaluate the amount of future material exposed by a theft as carefully as the amount of past traffic protected.

| Decision | Evidence needed | If the evidence falls short |
| --- | --- | --- |
| Adopt an idea for simulation | Explicit assumptions, failure case, observable outcome and baseline | Refine the question or publish an impossibility argument |
| Assemble a bench prototype | Defined interfaces, safe failure behaviour and reproducible dummy inputs | Continue isolated experiments and list the missing conditions |
| Combine components | Traceable claims, agreed formats, positive and negative tests, quantified coverage and a documented trust boundary | Isolate the failure and return it to its owning subproject |
| Recommend a use case | Independent reviews, reproducible builds, credible physical and operational evidence, comparison to alternatives, residual risk and recovery guidance | Publish limitations or recommend another approach |

Independent component work can progress while broader questions remain open. A favourable result for one workload does not qualify the others. The safety of any real deployment requires a separate, explicit assessment for the combination being deployed.

## Current boundary

The public tests use synthetic data. Never submit actual pads, secrets or private communications. The existing allocation model studies one direction and the first communication trial will use two parties. These are starting conditions. All research areas above remain in scope. See [current evidence](PROJECT_STATE.md) and [security reporting](SECURITY.md).
