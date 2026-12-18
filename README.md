# otp-lab

Can two people who occasionally meet in person exchange short messages that stay confidential for decades, even if someone records all traffic today?

This repository studies authenticated one-time pads (OTP) and the devices that would handle them. The first experiment tracks **positions only**. It cannot encrypt, send or receive anything. Never use it for real secrets.

## Run the experiment

Use Python 3.11 or later. No downloads, packages or network access are required.

```sh
python3 allocation.py
python3 -m unittest discover -s tests -v
```

Start with the [experiment specification](docs/01-allocation.md) and [results](PROJECT_STATE.md). A negative control passes when the observer catches a deliberately reproduced overlap. Intervals use half-open bounds, so `[0,4)` accounts for four positions and `[4,7)` starts at the next unused one.

## Why start with recovery?

Imagine a sender backs up a clean device, sends a message and restores the backup. Both the stored pad and the record of which positions were used could return to their original state. Even perfect random material cannot compensate for that mistake. This first model asks exactly which state must survive for the next send to be safe.

## Research programme

| Track | Decision to make | Evidence required |
| --- | --- | --- |
| Allocation and recovery | Can a sender survive crashes, restores and duplicates? | Reproducible counterexamples, explicit trust assumptions and bounded tests |
| Authentication and delivery | Can the receiver reject tampering, replays and cross-direction confusion? | Reviewed protocol specification, forgery budget and failure traces |
| Provisioning and custody | Can the parties generate, exchange, account for and retire material safely? | Entropy assessment, custody procedure and evidence for erasure claims |
| Device isolation | Can an untrusted phone relay messages without seeing plaintext or pads? | Reviewed data paths and hardware experiments with dummy inputs |
| Practical comparison | Does a dedicated device offer benefits worth its operational costs? | Comparison with maintained hybrid messaging and independently provisioned symmetric keys |
| Recovery keys | Would threshold sharing improve offline backup recovery? | A separate experiment measuring losses, compromise and recovery with dummy shares |

The [research charter](PROJECT_CHARTER.md) defines success. The [threat model](docs/threat-model.md) separates confidentiality from the other properties. [Project state](PROJECT_STATE.md) identifies what to run next.
