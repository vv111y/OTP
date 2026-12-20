# OTP

**Open research on one-time pads, secure communications and the protection of critical secrets.**

What would it take to send a message that stays private even if every packet is recorded and the observer eventually has unlimited computing power? The mathematics of the ideal one-time pad answers one part. This project investigates the rest, from generating secret material to deciding what a person can safely read on a screen.

[Charter](PROJECT_CHARTER.md) · [Roadmap](ROADMAP.md) · [Current results](PROJECT_STATE.md) · [Contribute](CONTRIBUTING.md) · [MITNC-1.0](LICENSE)

> **Experimental.** The current programs model allocation, capacity, framing and receiver decisions. They cannot protect a conversation. Keep real keys, pads and private messages out of the repository.

## Explore the research

| If you are interested in… | Start here |
| --- | --- |
| AI-assisted cryptography and the limits of prediction | [Perfect secrecy, context and authentication](docs/foundations.md) |
| Private correspondence, research teams and emergency communications | [Use cases and comparisons](docs/applications.md) |
| How much material text, files, voice and video actually consume | [One terabyte under five workloads](docs/capacity.md) |
| An isolated communicator with its own keyboard and display | [Proposed architecture](docs/architecture.md) and [hardware milestones](docs/projects/device.md) |
| Endpoint compromise, operating-system assistants and human error | [Threat model](docs/threat-model.md) and [endpoint trials](docs/projects/endpoints.md) |
| Backup recovery, remote access and network security | [Threshold custody](docs/projects/recovery.md) and [hybrid alternatives](docs/projects/infrastructure.md) |

## Run the experiments

The [experimental software manifest](verification/experimental-release.md) identifies the tested revision, file checksums, offline controls and separate opt-in trials. The [remaining evidence requirements](PROJECT_STATE.md#evidence-needed-to-resume) list the equipment and independent reviews still needed.

Python 3.11 or newer, standard library only. From a checkout of this repository, run the following commands offline.

```sh
python3 allocation.py
python3 capacity.py
python3 -m experiments.authentication.receiver
python3 -m unittest discover -s tests -v
```

Watch the first three positions after the sender restores a backup. The local counter releases them again. A ledger outside the backup avoids that particular failure. A [copy made during a send](research/lifecycle/live-results.md) can still duplicate permission to release the same positions.

The capacity calculation asks a different question. In the two-way voice example, the authentication pool runs out with **100 GB of data material left in each direction**. A bigger data pool alone would buy no extra days.

The [receiver demo](experiments/authentication/receiver.py) shows what reaches the display when packets arrive out of order. A bad tag costs one attempt and leaves the range free. The original can still display on the last attempt. Two failures can block it entirely. The demo supplies synthetic verdicts and plaintext.

## Take one task

The [subprojects](ROADMAP.md) have separate milestones, dependencies and evidence requirements. Pick an unclaimed [issue](https://github.com/vv111y/OTP/issues) or inspect the queue locally.

```sh
python3 roadmap.py --ready
python3 roadmap.py L2.1
```

Contributions can be a proof, counterexample, cost model, specification, implementation, hardware measurement or independent reproduction. A well-supported result against using a one-time pad for an application is welcome. Read the [contribution guide](CONTRIBUTING.md) and [security policy](SECURITY.md) before sharing data.

The software and original documentation are available under [MITNC-1.0](LICENSE) (source-available). Earlier revisions distributed under MIT retain their original license; this change does not alter third-party licensing.
